"""Geliştirme ölçümü: bir modelin bir kategoride ``dev_search`` bölmesindeki başarısı.

Kurallar (needs §5.3, §12.4):
- Yalnız ``dev_search`` ölçülür. ``dev_confirm`` protokol dondurulduktan sonra bir kez
  kullanılacak (S5); final test bu süreçten hiç ölçülmez (kapı zaten reddeder).
- Kusurlu görüntünün maskesi yoksa piksel metriğine alınmaz (eksik maske normal değildir).
- Piksel metriği için haritalar ve maskeler 256×256'ya getirilir (maske: en yakın komşu).
"""

from __future__ import annotations

import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.evaluation.metrics import bootstrap_auroc_ci, image_metrics, pixel_auroc
from adapt_vision.vision.analyzer import Analyzer

PIXEL_SIZE = 256
ALLOWED_PARTITIONS = ("dev_search",)


def _mask(raw_root: Path, image_relative: str, size: int) -> np.ndarray | None:
    parts = image_relative.split("/")
    if parts[2] == "good":
        return np.zeros((size, size), dtype=np.uint8)
    mask_path = raw_root / parts[0] / "ground_truth" / parts[2] / f"{Path(parts[3]).stem}_mask.png"
    if not mask_path.is_file():
        return None
    with Image.open(mask_path) as mask:
        return (np.asarray(mask.convert("L").resize((size, size), Image.NEAREST)) > 0).astype(
            np.uint8)


def evaluate_partition(analyzer: Analyzer, category: str, model_name: str,
                       partition: str = "dev_search") -> dict[str, Any]:
    if partition not in ALLOWED_PARTITIONS:
        raise AppError(ErrorCode.SPLIT_VIOLATION,
                       f"'{partition}' bu süreçten ölçülemez; yalnız dev_search.", 403)
    guard = analyzer.guard
    raw_root = guard.raw_root
    started = time.perf_counter()
    analyzer.bank_for(category)
    bank_seconds = time.perf_counter() - started

    labels, scores, defect_of = [], [], []
    masks, maps = [], []
    per_image_seconds = []
    for path in guard.research_paths(category, (partition,)):
        relative = path.relative_to(raw_root).as_posix()
        entry = guard.split.by_path[relative]
        t0 = time.perf_counter()
        score, heat = analyzer.score_map(path, category, PIXEL_SIZE)
        per_image_seconds.append(time.perf_counter() - t0)
        labels.append(int(entry["is_anomaly"]))
        scores.append(score)
        defect_of.append(entry["defect_type"])
        mask = _mask(raw_root, relative, PIXEL_SIZE)
        if mask is not None:
            masks.append(mask)
            maps.append(heat)

    by_defect: dict[str, Any] = {}
    normal_idx = [i for i, d in enumerate(defect_of) if d == "good"]
    groups = defaultdict(list)
    for i, defect in enumerate(defect_of):
        if defect != "good":
            groups[defect].append(i)
    for defect, idx in sorted(groups.items()):
        chosen = normal_idx + idx
        by_defect[defect] = image_metrics([labels[i] for i in chosen], [scores[i] for i in chosen])

    seconds = np.array(per_image_seconds) * 1000
    return {
        "schema_version": "1.0",
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "category": category,
        "model": model_name,
        "model_version": analyzer.encoder.version,
        "split_id": guard.split.split_id,
        "split_sha256": guard.split.assignments_hash,
        "partition": partition,
        "bank": analyzer.bank_for(category).meta,
        "image": {**image_metrics(labels, scores),
                  "auroc_ci95": bootstrap_auroc_ci(labels, scores)},
        "pixel": {**pixel_auroc(masks, maps), "resolution": PIXEL_SIZE},
        "by_defect_type": by_defect,
        "timing": {
            "bank_build_seconds": round(bank_seconds, 2),
            "per_image_ms_mean": round(float(seconds.mean()), 1) if len(seconds) else None,
            "per_image_ms_p95": (round(float(np.percentile(seconds, 95)), 1)
                                 if len(seconds) else None),
        },
        "scores": [{"defect_type": d, "is_anomaly": bool(y), "score": round(s, 4)}
                   for d, y, s in zip(defect_of, labels, scores, strict=True)],
    }
