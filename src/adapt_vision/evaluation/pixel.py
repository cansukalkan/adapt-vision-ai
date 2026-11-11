"""Piksel düzeyi lokalizasyon metrikleri (needs §13): pixel-AUROC ve AUPRO.

Haritalar ve maskeler önce sabit değerlendirme çözünürlüğüne (`EVAL_SIDE`, uzun kenar) indirilir:
harita bilinear, maske nearest ile. Böylece iki model ailesi aynı ölçekte karşılaştırılır.
AUPRO, bağlı bileşen (8-komşuluk) başına kapsanan piksel oranının ortalamasıdır. FPR ∈
[0, fpr_limit] aralığında integre edilip fpr_limit'e bölünür (protokol §3: 0,30).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from PIL import Image
from scipy import ndimage

from adapt_vision.evaluation.metrics import image_auroc

EVAL_SIDE = 256
AUPRO_FPR_LIMIT = 0.3
_EIGHT_CONNECTED = np.ones((3, 3), dtype=bool)


def to_eval_resolution(arr: np.ndarray, *, nearest: bool, side: int = EVAL_SIDE) -> np.ndarray:
    h, w = arr.shape
    scale = side / max(h, w)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    resample = Image.Resampling.NEAREST if nearest else Image.Resampling.BILINEAR
    img = Image.fromarray(np.asarray(arr, dtype=np.float32), mode="F")
    return np.asarray(img.resize(size, resample))


def _pairs(
    maps: Sequence[np.ndarray], masks: Sequence[np.ndarray]
) -> list[tuple[np.ndarray, np.ndarray]]:
    if len(maps) != len(masks) or len(maps) == 0:
        raise ValueError("maps ve masks aynı uzunlukta, boş olmayan diziler olmalı")
    pairs = []
    for amap, mask in zip(maps, masks, strict=True):
        m = np.asarray(amap, dtype=np.float64)
        k = np.asarray(mask) > 0
        if m.ndim != 2 or m.shape != k.shape:
            raise ValueError("harita ve maske aynı (H, W) boyutunda olmalı")
        if not np.isfinite(m).all():
            raise ValueError("harita sonlu olmalı")
        pairs.append((m, k))
    return pairs


def pixel_auroc(maps: Sequence[np.ndarray], masks: Sequence[np.ndarray]) -> float:
    pairs = _pairs(maps, masks)
    scores = np.concatenate([m.ravel() for m, _ in pairs])
    labels = np.concatenate([k.ravel() for _, k in pairs]).astype(int)
    return image_auroc(labels, scores)


def pro_curve(
    maps: Sequence[np.ndarray], masks: Sequence[np.ndarray], thresholds: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Her eşik için (FPR, PRO). Skor >= eşik pozitif sayılır."""
    pairs = _pairs(maps, masks)
    normal = np.sort(np.concatenate([m[~k] for m, k in pairs]))
    if normal.size == 0:
        raise ValueError("FPR için normal piksel gerekli")
    regions = []
    for m, k in pairs:
        labeled, n = ndimage.label(k, structure=_EIGHT_CONNECTED)
        regions += [np.sort(m[labeled == i]) for i in range(1, n + 1)]
    if not regions:
        raise ValueError("AUPRO için en az bir kusur bölgesi gerekli")
    t = np.asarray(thresholds, dtype=np.float64)
    fpr = 1.0 - np.searchsorted(normal, t, side="left") / normal.size
    pro = np.mean([1.0 - np.searchsorted(r, t, side="left") / r.size for r in regions], axis=0)
    return fpr, pro


def _area_up_to(x: np.ndarray, y: np.ndarray, limit: float) -> float:
    """x artan; [0, limit] aralığında trapez alanı, sınırda doğrusal ara değer."""
    keep = x <= limit
    xs, ys = x[keep], y[keep]
    if xs[-1] < limit:
        nxt = int(np.argmax(x > limit))
        x0, y0, x1, y1 = xs[-1], ys[-1], x[nxt], y[nxt]
        xs = np.r_[xs, limit]
        ys = np.r_[ys, y0 + (y1 - y0) * (limit - x0) / (x1 - x0)]
    return float(np.trapezoid(ys, xs))


def aupro(
    maps: Sequence[np.ndarray],
    masks: Sequence[np.ndarray],
    *,
    fpr_limit: float = AUPRO_FPR_LIMIT,
    n_thresholds: int = 1000,
) -> float:
    if not 0.0 < fpr_limit <= 1.0:
        raise ValueError("fpr_limit (0, 1] aralığında olmalı")
    pairs = _pairs(maps, masks)
    normal = np.concatenate([m[~k] for m, k in pairs])
    anomalous = np.concatenate([m[k] for m, k in pairs])
    if normal.size == 0 or anomalous.size == 0:
        raise ValueError("AUPRO için normal ve kusurlu piksel gerekli")
    grid = np.linspace(0.0, 1.0, n_thresholds)
    thresholds = np.unique(np.concatenate([
        np.quantile(normal, 1.0 - grid * fpr_limit),
        np.quantile(anomalous, grid),
        [-np.inf, np.inf],
    ]))[::-1]  # azalan eşik → artan FPR ve PRO
    fpr, pro = pro_curve([m for m, _ in pairs], [k for _, k in pairs], thresholds)
    return _area_up_to(fpr, pro, fpr_limit) / fpr_limit
