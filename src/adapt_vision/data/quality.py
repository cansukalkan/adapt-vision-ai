"""Görüntü kalite ölçümleri (needs §6.1 'Görsel doğrulama' ve 'Profil').

Ölçüm karar değildir: kalite alarmı tek başına silme veya karantina nedeni olmaz.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

QUALITY_FEATURES = ("blur_laplacian_var", "brightness_mean", "clipped_fraction", "contrast_std")


def laplacian_variance(gray: np.ndarray) -> float:
    g = gray.astype(np.float64)
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def to_gray(img: np.ndarray) -> np.ndarray:
    if img.ndim == 2:
        return img
    return np.asarray(Image.fromarray(img).convert("L"))


def gray_quality(gray: np.ndarray) -> dict[str, float]:
    g = np.asarray(gray)
    return {
        "blur_laplacian_var": laplacian_variance(g),
        "brightness_mean": float(g.mean() / 255.0),
        "clipped_fraction": float(((g <= 2) | (g >= 253)).mean()),
        "contrast_std": float(g.std() / 255.0),
    }


def image_quality(img: np.ndarray) -> dict[str, float]:
    return gray_quality(to_gray(img))
