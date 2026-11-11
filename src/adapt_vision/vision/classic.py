"""Klasik referans (needs §7.1, SHOULD; PB-41): sabit görsel özellikler + Mahalanobis skoru.

DL katkısını göstermek için düşük maliyetli kontrol. Özellikler şunlardır: kanal başına renk
histogramı, gradyan büyüklüğü histogramı ve kalite ölçümleri. Kovaryans, izine orantılı birim
matrise doğru büzülür (`shrinkage`). Lokalizasyon üretmez (`localizes = False`): ısı haritası
sabit skordur ve piksel metriklerine girmez.
"""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image
from pydantic import Field

from adapt_vision.data.quality import QUALITY_FEATURES, gray_quality
from adapt_vision.data.transforms import ResizePadSpec, resize_pad
from adapt_vision.domain.base import DomainModel
from adapt_vision.storage.hashing import sha256_file
from adapt_vision.vision.base import FitReport, ModelOutput


class ClassicConfig(DomainModel):
    image_size: int = Field(default=128, ge=16)
    color_bins: int = Field(default=16, ge=2)
    gradient_bins: int = Field(default=16, ge=2)
    shrinkage: float = Field(default=0.1, ge=0, le=1)


def classic_features(img: np.ndarray, config: ClassicConfig) -> np.ndarray:
    padded, _ = resize_pad(Image.fromarray(img).convert("RGB"),
                           ResizePadSpec(target=config.image_size), is_mask=False)
    arr = np.asarray(padded, dtype=np.float64) / 255.0
    n = arr.shape[0] * arr.shape[1]
    color = [np.histogram(arr[..., c], bins=config.color_bins, range=(0.0, 1.0))[0]
             for c in range(3)]
    gy, gx = np.gradient(arr.mean(axis=2))
    grad = np.histogram(np.hypot(gx, gy), bins=config.gradient_bins, range=(0.0, 1.0))[0]
    q = gray_quality(np.asarray(padded.convert("L")))
    return np.concatenate([np.concatenate(color) / n, grad / n, [q[k] for k in QUALITY_FEATURES]])


class ClassicAdapter:
    family = "classic"
    localizes = False

    def __init__(self, config: ClassicConfig, *, seed: int) -> None:
        self.config, self.seed = config, seed  # yöntem deterministiktir; seed kayıt içindir
        self._state: dict[str, np.ndarray] | None = None

    def fit(self, images: Sequence[np.ndarray]) -> FitReport:
        if len(images) < 2:
            raise ValueError("klasik referans için en az iki normal görüntü gerekli")
        start = time.perf_counter()
        x = np.stack([classic_features(img, self.config) for img in images])
        mean = x.mean(axis=0)
        std = x.std(axis=0)
        std[std < 1e-12] = 1.0
        z = (x - mean) / std
        cov = np.cov(z, rowvar=False)
        d = cov.shape[0]
        lam = self.config.shrinkage
        cov = (1.0 - lam) * cov + lam * (np.trace(cov) / d) * np.eye(d)
        self._state = {"mean": mean, "std": std, "precision": np.linalg.pinv(cov)}
        return FitReport(n_images=len(images), seconds=time.perf_counter() - start)

    def _score(self, img: np.ndarray) -> float:
        assert self._state is not None
        z = (classic_features(img, self.config) - self._state["mean"]) / self._state["std"]
        return float(np.sqrt(max(float(z @ self._state["precision"] @ z), 0.0)))

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]:
        if self._state is None:
            raise RuntimeError("predict öncesi fit (veya load) gerekli")
        outputs = []
        for img in images:
            score = self._score(img)
            outputs.append(ModelOutput(score, np.full(img.shape[:2], score, dtype=np.float32)))
        return outputs

    def save(self, path: Path) -> str:
        if self._state is None:
            raise RuntimeError("kaydetmeden önce fit gerekli")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as fh:
            np.savez(fh, config=np.array(json.dumps(self.config.model_dump(mode="json"))),
                     **self._state)
        return sha256_file(path)

    @classmethod
    def load(cls, path: Path, *, seed: int) -> ClassicAdapter:
        with np.load(path, allow_pickle=False) as data:
            adapter = cls(ClassicConfig.model_validate_json(str(data["config"])), seed=seed)
            adapter._state = {k: data[k] for k in ("mean", "std", "precision")}
        return adapter
