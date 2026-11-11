"""İzinli veri eylemleri için ön işleme (needs §11.1 'D — Veri', §12.4).

Işık normalizasyonu çıkarım ön işlemesidir. Train ve değerlendirme görüntülerine aynı biçimde
uygulanır ve aday pipeline'ın parçasıdır (needs §12.4). Augmentasyon yalnız train'e kopya ekler;
değerlendirme havuzu ve etiketleri değişmez. Augmentasyon önce, normalizasyon sonra uygulanır.
Böylece train dağılımı değerlendirme pipeline'ıyla aynı kalır. Augmentasyon aralıkları (küresel
kazanç 0,8–1,2, σ ≤ 0,75 @256 px) görülmemiş şiddete (3) ulaşmaz.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

import numpy as np
from PIL import Image, ImageFilter
from pydantic import Field
from scipy import ndimage

from adapt_vision.data.corruptions import REFERENCE_SIDE
from adapt_vision.domain.base import DomainModel

PREPROCESS_VERSION = "preprocess_v1"
TARGET_LUMA = 127.5
AUG_GAIN = (0.8, 1.2)
AUG_SIGMA_REF = (0.0, 0.75)
_LUMA = np.array([0.299, 0.587, 0.114])


class PreprocessConfig(DomainModel):
    illumination: Literal["none", "gain_normalize", "flatfield"] = "none"
    augmentation: Literal["none", "photometric"] = "none"
    augment_copies: int = Field(default=1, ge=1, le=4)


def _scale(img: np.ndarray, gain: np.ndarray | float) -> np.ndarray:
    return np.clip(np.rint(img.astype(np.float64) * gain), 0, 255).astype(np.uint8)


def normalize_illumination(img: np.ndarray, method: str) -> np.ndarray:
    if method == "none":
        return img
    luma = img.astype(np.float64) @ _LUMA
    if method == "gain_normalize":
        return _scale(img, TARGET_LUMA / max(float(luma.mean()), 1.0))
    if method == "flatfield":
        # düşük frekanslı aydınlatma alanı bölünür; ortalama parlaklık korunur
        background = ndimage.gaussian_filter(luma, sigma=max(img.shape[:2]) / 8, mode="nearest")
        gain = background.mean() / np.maximum(background, 1.0)
        return _scale(img, gain[..., None])
    raise ValueError(f"bilinmeyen ışık normalizasyonu: {method}")


def preprocess_eval(img: np.ndarray, config: PreprocessConfig) -> np.ndarray:
    return normalize_illumination(img, config.illumination)


def augment_train(
    images: Sequence[np.ndarray], config: PreprocessConfig, *, seed: int
) -> list[np.ndarray]:
    out = list(images)
    if config.augmentation == "none":
        return out
    rng = np.random.default_rng(seed)
    for _ in range(config.augment_copies):
        for img in images:
            jittered = _scale(img, rng.uniform(*AUG_GAIN))
            sigma = rng.uniform(*AUG_SIGMA_REF) * max(img.shape[:2]) / REFERENCE_SIDE
            if sigma > 0:
                jittered = np.asarray(Image.fromarray(jittered)
                                      .filter(ImageFilter.GaussianBlur(radius=sigma)))
            out.append(jittered)
    return out


def preprocess_train(
    images: Sequence[np.ndarray], config: PreprocessConfig, *, seed: int
) -> list[np.ndarray]:
    return [preprocess_eval(img, config) for img in augment_train(images, config, seed=seed)]
