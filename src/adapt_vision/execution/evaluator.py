"""Ortak deney önbelleği, maliyet üst tahmini ve süreç izolasyonu (needs §9.2, §11.4; DEC-004 §3).

Önbellek anahtarı yapılandırma × kategori × seed'dir (DEC-003 §4). Hedef koşul ve politika
anahtarda yoktur, çünkü bir deney bütün dev koşullarını değerlendirir. Önbellekten gelen sonuçta
orijinal ölçülen maliyet döner: bütçeden sanal (önbelleksiz) maliyet düşülür (needs §11.4).
Başarısız deneyler de önbellekte kalır; kopmada yeniden oynatma aynı sonucu görür.

İzole kipte (Colab) deney `spawn` ile açılan ayrı süreçte koşar ve rezervin süresini aşarsa
durdurulur (`TOOL_TIMEOUT`). Bu kipte `embedder` verilmez: gömme drift'i betimseldir ve
politikalara gitmez (DEC-004 §1).
"""

from __future__ import annotations

import json
import multiprocessing as mp
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from adapt_vision.data.bundle import BundleContents
from adapt_vision.data.corruptions import CorruptionSpec
from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.errors import ErrorCode
from adapt_vision.domain.resources import ResourceUsage
from adapt_vision.execution import experiment
from adapt_vision.execution.catalog import ExperimentConfig
from adapt_vision.storage.atomic import json_bytes

ExperimentFn = Callable[..., dict[str, Any]]


def upper_cost(action_ids: Sequence[str], catalog: ActionCatalog) -> dict[str, float]:
    if not action_ids:
        raise ValueError("başlangıç yapılandırması politika bütçesine yazılmaz (DEC-004 §3)")
    total: dict[str, float] = {}
    for action_id in action_ids:
        spec = catalog.get(action_id)
        if not spec.upper_cost:
            raise ValueError(f"{action_id}: maliyet üst tahmini yok (katalog dondurulmamış)")
        for k, v in spec.upper_cost.items():
            total[k] = total.get(k, 0.0) + v
    return total


def timeout_seconds(cost: Mapping[str, float]) -> float | None:
    limit = max(cost.get("gpu_seconds", 0.0), cost.get("wall_seconds", 0.0))
    return limit if limit > 0 else None


def cache_path(cache_root: Path, category: str, seed: int, config_key: str) -> Path:
    """Ortak önbellek yolu: yapılandırma × kategori × seed (DEC-003 §4)."""
    return cache_root / category / f"seed{seed}" / config_key[:16]


@dataclass(frozen=True)
class Evaluation:
    metrics: dict[str, Any]
    cache_hit: bool

    @property
    def ok(self) -> bool:
        return self.metrics.get("status") == "ok"

    @property
    def cost(self) -> dict[str, float]:
        return ResourceUsage.model_validate(self.metrics["resources"]).budget_vector()


def _load(out_dir: Path, config: ExperimentConfig) -> dict[str, Any] | None:
    path = out_dir / "metrics.json"
    if not path.exists():
        return None
    saved = json.loads(path.read_text(encoding="utf-8"))
    return saved if saved.get("config_key") == config.key() else None


def _child(fn: ExperimentFn, contents, config, out_dir: Path, kwargs: dict[str, Any]) -> None:
    fn(contents, config=config, out_dir=out_dir, **kwargs)


def run_isolated(fn: ExperimentFn, contents, config: ExperimentConfig, out_dir: Path,
                 timeout: float, kwargs: dict[str, Any]) -> dict[str, Any]:
    proc = mp.get_context("spawn").Process(target=_child,
                                           args=(fn, contents, config, out_dir, kwargs))
    start = time.perf_counter()
    proc.start()
    proc.join(timeout)
    if proc.is_alive():
        proc.terminate()
        proc.join()
        wall = time.perf_counter() - start
        cuda = experiment._planned_device(config) == "cuda"
        usage = ResourceUsage(device="cuda" if cuda else "cpu", gpu_seconds=wall if cuda else 0.0,
                              wall_seconds=wall, failed=True)
        failure = {"status": "failed", "config_key": config.key(),
                   "error": f"{ErrorCode.TOOL_TIMEOUT.value}: {timeout:.0f} s aşıldı",
                   "resources": usage.model_dump(mode="json")}
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "metrics.json").write_bytes(json_bytes(failure))
        return failure
    saved = _load(out_dir, config)
    if saved is None:
        raise RuntimeError(f"izole deney sonuç yazmadan bitti (çıkış kodu {proc.exitcode})")
    return saved


class CachedEvaluator:
    def __init__(
        self,
        contents: BundleContents | None,
        *,
        category: str,
        seed: int,
        cache_root: Path,
        conditions: Sequence[CorruptionSpec] = (),
        assets: experiment.ModelAssets | None = None,
        embedder=None,
        n_bootstrap: int = 2000,
        isolate: bool = False,
        experiment_fn: ExperimentFn | None = None,
    ) -> None:
        self.contents = contents
        self.category, self.seed = category, seed
        self.cache_root = cache_root
        self.isolate = isolate
        self._fn = experiment_fn or experiment.run_experiment
        self._kwargs = {"category": category, "seed": seed, "conditions": tuple(conditions),
                        "assets": assets, "embedder": embedder, "n_bootstrap": n_bootstrap}

    def path_for(self, config: ExperimentConfig) -> Path:
        return cache_path(self.cache_root, self.category, self.seed, config.key())

    def __call__(self, config: ExperimentConfig, *, timeout: float | None = None) -> Evaluation:
        out_dir = self.path_for(config)
        saved = _load(out_dir, config)
        if saved is not None:
            return Evaluation(saved, cache_hit=True)
        if self.isolate and timeout is not None:
            metrics = run_isolated(self._fn, self.contents, config, out_dir, timeout,
                                   self._kwargs)
            return Evaluation(metrics, cache_hit=False)
        try:
            metrics = self._fn(self.contents, config=config, out_dir=out_dir, **self._kwargs)
        except Exception:
            saved = _load(out_dir, config)
            if saved is None or saved.get("status") != "failed":
                raise
            metrics = saved
        return Evaluation(metrics, cache_hit=False)
