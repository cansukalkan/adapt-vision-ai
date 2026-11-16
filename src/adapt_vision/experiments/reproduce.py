"""Yeniden üretim testi (needs FR-19, NFR-01–02, AC-10).

Ön kayıtlı matristen seçilen kampanyaların son incumbent'ı, **boş bir önbellek klasörüyle**
(bütün özellikler ve bankalar sıfırdan hesaplanır) yeniden ölçülür. Sonuç, veri tabanında
kayıtlı AUROC ile karşılaştırılır. Tolerans 1e-6'dır: aynı kod, aynı veri ve aynı seed aynı
sonucu vermelidir.

Seçim sonuçlardan bağımsızdır: her koşuldan, kampanya kimliğine göre sıralı ilk "kabul
edilmiş adayı olan" kampanya alınır.
"""

from __future__ import annotations

import shutil
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from adapt_vision.experiments.evaluate import ModelConfig

TOLERANCE = 1e-6


def choose_campaigns(views: list[dict[str, Any]], conditions: list[str]) -> list[dict[str, Any]]:
    chosen = []
    for condition in conditions:
        pool = sorted((v for v in views if v["condition"] == condition and v["accepted"] > 0),
                      key=lambda v: v["id"])
        if pool:
            chosen.append(pool[0])
    return chosen


def reproduce(views: list[dict[str, Any]],
              evaluator_for: Callable[[str, int, Path], Any]) -> dict[str, Any]:
    """``evaluator_for(kategori, seed, önbellek_klasörü)`` yeni bir değerlendirici döndürür."""
    rows = []
    for view in views:
        cache = Path(tempfile.mkdtemp(prefix="adapt-repro-"))
        try:
            start = time.perf_counter()
            evaluator = evaluator_for(view["category"], view["seed"], cache)
            result = evaluator.evaluate(ModelConfig.from_dict(view["incumbent_config"]),
                                        view["condition"])
            seconds = time.perf_counter() - start
            features = sum(1 for _ in (cache / "features").rglob("*.npy"))
        finally:
            shutil.rmtree(cache, ignore_errors=True)
        recorded = view["incumbent_auroc"]
        rows.append({"campaign_id": view["id"], "policy": view["policy"],
                     "condition": view["condition"], "seed": view["seed"],
                     "config": view["incumbent_config"], "recorded_auroc": recorded,
                     "reproduced_auroc": result["auroc"],
                     "abs_difference": abs(result["auroc"] - recorded),
                     "within_tolerance": abs(result["auroc"] - recorded) <= TOLERANCE,
                     "cold_cache_features_computed": features,
                     "wall_seconds": round(seconds, 1)})
    return {"tolerance": TOLERANCE, "runs": rows,
            "ok": bool(rows) and all(r["within_tolerance"] for r in rows)}
