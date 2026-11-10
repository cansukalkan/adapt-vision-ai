"""Görsel anomali modeli sözleşmesi (ADR-001). Domain/politika katmanları yalnız bunu görür."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class ModelOutput:
    score: float  # anomali skoru; olasılık değildir (needs §2.1)
    anomaly_map: np.ndarray  # orijinal görüntü koordinatlarında (H, W) float32


@dataclass(frozen=True)
class FitReport:
    n_images: int
    memory_bank_size: int
    seconds: float


class AnomalyModel(Protocol):
    family: str

    def fit(self, images: Sequence[np.ndarray]) -> FitReport: ...

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]: ...

    def save(self, path: Path) -> str: ...


def load_rgb(path: Path) -> np.ndarray:
    with Image.open(path) as img:
        return np.asarray(img.convert("RGB"))
