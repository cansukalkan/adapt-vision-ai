"""Muayene modeli v3 aday araması (DEC-010).

Her aday × kategori için:
  1. Banka kilitli split'in ``train`` bölmesinden kurulur (demo görüntüleri hariç;
     v1 ile aynı kural).
  2. ``dev_search`` ve ``dev_confirm`` görüntüleri skorlanır; ``final_test``'e dokunulmaz.
  3. Seçim yalnız ``dev_search`` AUROC'u ile yapılır (DEC-010 §3).
  4. Eşik ``dev_search``'te seçilir, eşikli metrikler ``dev_confirm``'de raporlanır (§4).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from adapt_vision.evaluation.metrics import bootstrap_auroc_ci, image_metrics
from adapt_vision.evaluation.thresholds import (
    bootstrap_balanced_accuracy_ci,
    normal_max_threshold,
    threshold_metrics,
    youden_threshold,
)

CATEGORIES = ("capsule", "tile", "zipper", "screw", "pill", "wood")
CANDIDATE_ORDER = ("v1", "pc224", "pc256", "pc320")
TIE_MARGIN = 0.005
MAX_MS_PER_IMAGE = 1000.0

Scorer = Callable[[Path], float]


def labelled(guard, category: str, partition: str) -> list[tuple[Path, int, str]]:
    if partition not in ("dev_search", "dev_confirm"):
        raise ValueError("Aday araması yalnız dev_search / dev_confirm kullanır (DEC-010 §1).")
    rows = []
    for path in guard.research_paths(category, (partition,)):
        entry = guard.split.by_path[path.relative_to(guard.raw_root).as_posix()]
        rows.append((path, int(entry["is_anomaly"]), entry["defect_type"]))
    return rows


def score_partition(scorer: Scorer, rows) -> tuple[list[int], list[float], list[str], float]:
    labels, scores, defects, elapsed = [], [], [], []
    for path, label, defect in rows:
        t0 = time.perf_counter()
        scores.append(float(scorer(path)))
        elapsed.append(time.perf_counter() - t0)
        labels.append(label)
        defects.append(defect)
    return labels, scores, defects, float(np.mean(elapsed) * 1000) if elapsed else 0.0


def evaluate_cell(candidate: str, category: str, scorer: Scorer, reference_scores: list[float],
                  search_rows, confirm_rows, fit_seconds: float) -> dict[str, Any]:
    s_labels, s_scores, s_defects, s_ms = score_partition(scorer, search_rows)
    c_labels, c_scores, c_defects, c_ms = score_partition(scorer, confirm_rows)
    youden = youden_threshold(s_labels, s_scores)
    normal_max = normal_max_threshold(reference_scores)
    return {
        "candidate": candidate, "category": category, "fit_seconds": round(fit_seconds, 1),
        "ms_per_image": round((s_ms * len(s_scores) + c_ms * len(c_scores))
                              / max(1, len(s_scores) + len(c_scores)), 1),
        "dev_search": {**image_metrics(s_labels, s_scores),
                       "auroc_ci95": bootstrap_auroc_ci(s_labels, s_scores)},
        "dev_confirm": {**image_metrics(c_labels, c_scores),
                        "auroc_ci95": bootstrap_auroc_ci(c_labels, c_scores)},
        "thresholds": {"youden_dev_search": youden, "normal_max": normal_max},
        "confirm_at_youden": {**threshold_metrics(c_labels, c_scores, youden),
                              "balanced_accuracy_ci95": bootstrap_balanced_accuracy_ci(
                                  c_labels, c_scores, youden)},
        "confirm_at_normal_max": threshold_metrics(c_labels, c_scores, normal_max),
        "search_at_youden": threshold_metrics(s_labels, s_scores, youden),
        "scores": {
            "dev_search": [{"defect": d, "y": y, "s": round(s, 5)}
                           for d, y, s in zip(s_defects, s_labels, s_scores, strict=True)],
            "dev_confirm": [{"defect": d, "y": y, "s": round(s, 5)}
                            for d, y, s in zip(c_defects, c_labels, c_scores, strict=True)],
            "reference": [round(s, 5) for s in reference_scores],
        },
    }


def choose(cells: list[dict[str, Any]]) -> dict[str, Any]:
    """DEC-010 §3: en yüksek ortalama dev_search AUROC; fark < 0,005 ise daha hızlı aday."""
    summary = []
    for candidate in CANDIDATE_ORDER:
        rows = [c for c in cells if c["candidate"] == candidate]
        if not rows:
            continue
        aurocs = [c["dev_search"]["auroc"] for c in rows]
        summary.append({
            "candidate": candidate, "categories": len(rows),
            "mean_dev_search_auroc": float(np.mean(aurocs)),
            "mean_ms_per_image": float(np.mean([c["ms_per_image"] for c in rows])),
        })
    eligible = [s for s in summary if s["candidate"] != "v1"
                and s["mean_ms_per_image"] <= MAX_MS_PER_IMAGE]
    if not eligible:
        return {"summary": summary, "chosen": None, "reason": "uygun aday yok"}
    best = max(s["mean_dev_search_auroc"] for s in eligible)
    near = [s for s in eligible if best - s["mean_dev_search_auroc"] < TIE_MARGIN]
    chosen = min(near, key=lambda s: CANDIDATE_ORDER.index(s["candidate"]))
    reason = (f"en yüksek ortalama dev_search AUROC {best:.4f}; "
              f"{TIE_MARGIN} içindeki adaylardan en hızlısı (küçük girdi)")
    return {"summary": summary, "chosen": chosen["candidate"], "reason": reason}
