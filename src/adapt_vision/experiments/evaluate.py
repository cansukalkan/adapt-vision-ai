"""Aday değerlendirici: bir model yapılandırmasını bir koşulda ``dev_search`` üzerinde ölçer.

Final test ve ``dev_confirm`` hiç kullanılmaz. Maliyet olarak gerçek geçen duvar saati ve
süreç CPU saniyesi kaydedilir. Önbelleğe alınmış özellikler bütün yöntemler için aynı biçimde
paylaşılır; bu yüzden önbellek hiçbir seçiciye haksız avantaj sağlamaz (needs §12.2). Yine de
her adayın gerçek süresi ayrı yazılır.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.evaluation.metrics import bootstrap_auroc_ci, image_metrics
from adapt_vision.experiments.conditions import apply_condition
from adapt_vision.vision.bank import BankConfig, build_bank, cached_features
from adapt_vision.vision.encoder import Encoder

EVALUATOR_VERSION = "candidate-eval-v1"


@dataclass(frozen=True)
class ModelConfig:
    feature_layer: int = 9
    input_size: int = 224
    max_patches: int = 5000
    k: int = 1
    data_transform: str | None = None
    bank_augment: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ModelConfig:
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})

    def with_changes(self, changes: dict[str, Any]) -> ModelConfig:
        unknown = set(changes) - set(self.__dataclass_fields__)
        if unknown:
            raise ValueError(f"Katalog dışı değişiklik: {sorted(unknown)}")
        return replace(self, **changes)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def key(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True)


def _by_defect(labels: list[int], scores: list[float], defects: list[str]) -> dict[str, Any]:
    """Her kusur türü, bölmedeki bütün normallere karşı (Hata Analisti'nin hata profili)."""
    normal = [i for i, d in enumerate(defects) if d == "good"]
    out = {}
    for defect in sorted({d for d in defects if d != "good"}):
        idx = normal + [i for i, d in enumerate(defects) if d == defect]
        metric = image_metrics([labels[i] for i in idx], [scores[i] for i in idx])
        out[defect] = {"auroc": metric["auroc"], "n": metric["n_anomalous"]}
    return out


class CandidateEvaluator:
    def __init__(self, guard: SplitGuard, category: str, conditions: dict[str, Any],
                 cache_dir: Path, excluded_train: set[Path] | None = None,
                 bank_base: BankConfig = BankConfig()):  # noqa: B008 - değişmez dataclass
        self.guard = guard
        self.category = category
        self.conditions = conditions
        self.cache_dir = cache_dir
        self.excluded = excluded_train or set()
        self.bank_base = bank_base
        self._encoders: dict[tuple, Encoder] = {}
        self._results: dict[tuple[str, str], dict[str, Any]] = {}

    def _encoder(self, config: ModelConfig) -> Encoder:
        key = (config.feature_layer, config.input_size, config.data_transform)
        if key not in self._encoders:
            self._encoders[key] = Encoder(feature_layer=config.feature_layer,
                                          input_size=config.input_size,
                                          transform=config.data_transform)
        return self._encoders[key]

    def evaluate(self, config: ModelConfig, condition: str) -> dict[str, Any]:
        cache_key = (config.key(), condition)
        if cache_key in self._results:
            return {**self._results[cache_key], "reused": True}
        if condition not in self.conditions:
            raise ValueError(f"Bilinmeyen koşul: {condition}")
        spec = self.conditions[condition]["transform"]
        wall0, cpu0 = time.perf_counter(), time.process_time()

        encoder = self._encoder(config)
        bank_config = replace(self.bank_base, max_patches=config.max_patches, k=config.k,
                              augment=config.bank_augment)
        train = [p for p in self.guard.research_paths(self.category, ("train",))
                 if p not in self.excluded]
        bank = build_bank(self.category, train, encoder, self.cache_dir, bank_config)

        labels, scores, defects = [], [], []
        for path in self.guard.research_paths(self.category, ("dev_search",)):
            relative = path.relative_to(self.guard.raw_root).as_posix()
            entry = self.guard.split.by_path[relative]
            variant = None
            if spec is not None:
                variant = (condition, lambda im, s=spec: apply_condition(im, s))
            score, _ = bank.score(cached_features(encoder, path, self.cache_dir, variant))
            labels.append(int(entry["is_anomaly"]))
            scores.append(score)
            defects.append(entry["defect_type"])
        metrics = image_metrics(labels, scores)
        result = {
            "condition": condition,
            "config": config.to_dict(),
            "encoder_version": encoder.version,
            "evaluator_version": EVALUATOR_VERSION,
            "partition": "dev_search",
            "auroc": metrics["auroc"],
            "auroc_ci95": bootstrap_auroc_ci(labels, scores, resamples=1000),
            "n": metrics["n"],
            "n_anomalous": metrics["n_anomalous"],
            "cost": {"wall_seconds": round(time.perf_counter() - wall0, 3),
                     "cpu_seconds": round(time.process_time() - cpu0, 3)},
            "by_defect_type": _by_defect(labels, scores, defects),
            "reused": False,
        }
        self._results[cache_key] = result
        return result
