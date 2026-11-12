"""Pilot maliyet ölçümü ve katalog dondurma (needs §11.1–11.3, §12.2; S3 çıkış kapısı).

Katalogdaki her uygulanabilir pahalı eylem, ailenin başlangıç yapılandırmasına tek başına
uygulanır ve pilot kategorisinde bir kez koşulur. EfficientAD için ayrıca bir adım ızgarası
koşulur (ADR-010). Pilotun amacı maliyet ölçümü ve fizibilitedir: katalog içeriği pilot
sonucuna göre değiştirilmez, yalnız maliyet üst tahminleri doldurulur. Başarısız koşular da
maliyete dahildir. Analiz eylemlerinin maliyeti doğrudan ölçülür.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from adapt_vision.analysis.drift import drift_summary
from adapt_vision.analysis.error_profile import error_profile
from adapt_vision.analysis.quality_profile import quality_profile, quality_table
from adapt_vision.data.bundle import BundleContents
from adapt_vision.data.corruptions import CorruptionSpec
from adapt_vision.data.quality import QUALITY_FEATURES
from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.enums import ActionFamily, Split
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.execution import experiment
from adapt_vision.execution.catalog import (
    ExperimentConfig,
    applicable,
    apply_action,
    freeze,
    initial_config,
    with_upper_costs,
)
from adapt_vision.execution.resources import ResourceMeter
from adapt_vision.vision.base import load_rgb

PILOT_COLUMNS = ["family", "action_id", "config_key", "status", "gpu_seconds", "cpu_seconds",
                 "wall_seconds", "peak_vram_bytes", "storage_bytes", "fit_seconds",
                 "clean_auroc", "mean_dev_auroc"]
COST_KEYS = ("gpu_seconds", "cpu_seconds", "wall_seconds", "storage_bytes")


def pilot_plan(
    catalog: ActionCatalog, families: Sequence[ModelFamily], ead_step_grid: Sequence[int] = ()
) -> list[tuple[str, str, ExperimentConfig]]:
    plan: list[tuple[str, str, ExperimentConfig]] = []
    for family in families:
        base = initial_config(family)
        plan.append((family, "baseline", base))
        plan += [(family, a.id, apply_action(base, a)) for a in catalog.actions
                 if a.expensive and applicable(a, family)]
        if family == "efficientad":  # temel adım sayısı zaten "baseline" satırı
            plan += [(family, f"ead_steps_{n}",
                      base.model_copy(update={"model": {**base.model, "train_steps": n}}))
                     for n in ead_step_grid if n != base.model["train_steps"]]
    return plan


def _row(family: str, action_id: str, config_key: str, m: dict[str, Any]) -> dict[str, Any]:
    res = m.get("results", {})
    dev = [r["image_auroc"] for n, r in res.items()
           if n != "clean" and r.get("image_auroc") is not None]
    r = m["resources"]
    return {"family": family, "action_id": action_id, "config_key": config_key,
            "status": m["status"], **{k: r[k] for k in COST_KEYS},
            "peak_vram_bytes": r.get("peak_vram_bytes"),
            "fit_seconds": m.get("fit", {}).get("seconds"),
            "clean_auroc": res.get("clean", {}).get("image_auroc"),
            "mean_dev_auroc": sum(dev) / len(dev) if dev else None}


def _measured(action_id: str, work) -> dict[str, Any]:
    meter = ResourceMeter(device="cpu")
    with meter:
        work()
    u = meter.usage
    return {"family": "any", "action_id": action_id, "config_key": None, "status": "ok",
            **{k: getattr(u, k) for k in COST_KEYS}, "peak_vram_bytes": None,
            "fit_seconds": None, "clean_auroc": None, "mean_dev_auroc": None}


def run_pilot(
    contents: BundleContents,
    *,
    category: str,
    catalog: ActionCatalog,
    families: Sequence[ModelFamily],
    seed: int,
    out_dir: Path,
    conditions: Sequence[CorruptionSpec] = (),
    assets: experiment.ModelAssets | None = None,
    embedder=None,
    ead_step_grid: Sequence[int] = (),
    n_bootstrap: int = 500,
) -> pd.DataFrame:
    rows = []
    first_baseline: Path | None = None
    for family, action_id, config in pilot_plan(catalog, families, ead_step_grid):
        run_dir = out_dir / family / action_id
        try:
            m = experiment.run_or_resume(contents, category=category, config=config, seed=seed,
                                         out_dir=run_dir, conditions=conditions, assets=assets,
                                         embedder=embedder, n_bootstrap=n_bootstrap)
        except Exception:
            if not (run_dir / "metrics.json").exists():
                raise
            m = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
        rows.append(_row(family, action_id, config.key(), m))
        if action_id == "baseline" and first_baseline is None and m["status"] == "ok":
            first_baseline = run_dir

    idx = contents.index[contents.index.category == category]
    keep = idx[idx.split.isin([Split.TRAIN.value, Split.DEV_SEARCH.value])]
    images = [(a, load_rgb(contents.root / u))
              for a, u in zip(keep.asset_id, keep.raw_uri, strict=True)]

    def quality_work() -> None:
        table = quality_table(images)
        quality_profile(table)
        drift_summary(table, table, QUALITY_FEATURES)

    rows.append(_measured("a_quality_profile", quality_work))
    if first_baseline is not None:
        saved = json.loads((first_baseline / "metrics.json").read_text(encoding="utf-8"))
        preds = pd.read_parquet(first_baseline / "conditions" / "clean" / "predictions.parquet")
        if saved["threshold"] is not None:
            rows.append(_measured("a_error_subgroups",
                                  lambda: error_profile(preds, saved["threshold"])))
    table = pd.DataFrame(rows, columns=PILOT_COLUMNS)
    out_dir.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_dir / "pilot_costs.csv", index=False)
    return table


def upper_costs_from_pilot(
    pilot: pd.DataFrame, catalog: ActionCatalog
) -> dict[str, dict[str, float]]:
    """Ailelere göre en kötü ölçüm (başarısızlar dahil) = eylemin maliyet tabanı."""
    ids = {a.id for a in catalog.actions}
    costs: dict[str, dict[str, float]] = {}
    for action_id, rows in pilot[pilot.action_id.isin(ids)].groupby("action_id"):
        costs[str(action_id)] = {k: float(rows[k].max()) for k in COST_KEYS}
    return costs


def for_families(catalog: ActionCatalog, families: Sequence[ModelFamily]) -> ActionCatalog:
    """Arama ailelerinin hiçbirine uygulanamayan D/M eylemlerini çıkarır (DEC-003 kapsam kararı).

    Analiz ve stop eylemleri aileden bağımsızdır ve korunur.
    """
    kept = tuple(a for a in catalog.actions
                 if a.family not in (ActionFamily.DATA, ActionFamily.MODEL)
                 or any(applicable(a, f) for f in families))
    return ActionCatalog.model_validate({**catalog.model_dump(), "actions": kept})


def freeze_from_pilot(
    catalog: ActionCatalog, pilot: pd.DataFrame, *, now: datetime, pilot_ref: str,
    safety: float = 1.5, families: Sequence[ModelFamily] | None = None,
) -> ActionCatalog:
    if families is not None:
        catalog = for_families(catalog, families)
    priced = with_upper_costs(catalog, upper_costs_from_pilot(pilot, catalog), safety=safety)
    return freeze(priced, now=now, pilot_ref=pilot_ref)
