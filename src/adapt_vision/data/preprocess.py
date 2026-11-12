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
from scipy import fft as sp_fft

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


def _flatfield_background(luma: np.ndarray, sigma: float) -> np.ndarray:
    """`ndimage.gaussian_filter(luma, sigma, mode="nearest")` ile aynı sonuç, FFT ile.

    σ = kenar/8 olduğundan çekirdek yarıçapı ~kenar/2'dir; doğrudan konvolüsyon 1024 px
    görüntüde saniyeler sürer (S3 pilotu: flatfield koşusu 990 s). Kenar tekrarıyla dolgu
    `mode="nearest"`, kesme yarıçapı scipy'nin varsayılanı (truncate=4) ile aynıdır.
    """
    radius = int(4.0 * sigma + 0.5)
    x = np.arange(-radius, radius + 1)
    kernel = np.exp(-0.5 * (x / sigma) ** 2)
    kernel /= kernel.sum()
    out = np.pad(luma, radius, mode="edge")
    for axis in (0, 1):
        n = out.shape[axis]
        size = sp_fft.next_fast_len(n + kernel.size - 1, real=True)
        spec = sp_fft.rfft(out, size, axis=axis) * np.expand_dims(
            sp_fft.rfft(kernel, size), 1 - axis)
        full = sp_fft.irfft(spec, size, axis=axis)
        out = np.take(full, np.arange(radius, radius + n), axis=axis)  # "same" hizası
    return out[radius:-radius, radius:-radius]


def normalize_illumination(img: np.ndarray, method: str) -> np.ndarray:
    if method == "none":
        return img
    luma = img.astype(np.float64) @ _LUMA
    if method == "gain_normalize":
        return _scale(img, TARGET_LUMA / max(float(luma.mean()), 1.0))
    if method == "flatfield":
        # düşük frekanslı aydınlatma alanı bölünür; ortalama parlaklık korunur
        background = _flatfield_background(luma, max(img.shape[:2]) / 8)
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
