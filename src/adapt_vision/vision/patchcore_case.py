"""PatchCore modelini (v3) vaka zincirine bağlayan bağdaştırıcı.

Vaka zinciri ``Analyzer`` benzeri bir nesne bekler: ``guard``, ``encoder.version``,
``train_paths``, ``bank_for`` (``meta``, ``normal_reference_max``, ``reference_scores``,
``score``) ve ``features``. Bu sınıf aynı arayüzü PatchCore ile sağlar ve ek olarak her
kategorinin **karar eşiğini** (DEC-010: dev_search'te Youden) taşır.

Isı haritası yalnız gösterim içindir: girdi çözünürlüğünde σ = 4 Gauss yumuşatma, sonra
orijinal boyuta büyütme (DEC-010 §2). Skoru etkilemez.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.data.split_lock import load_locked_split
from adapt_vision.vision.heatmap import OVERLAY_ALPHA, colorize
from adapt_vision.vision.patchcore import (
    CANDIDATES,
    PATCHCORE_VERSION,
    PatchCoreEncoder,
    PatchCoreModel,
    features_for,
    fit,
)

SMOOTH_SIGMA = 4.0


class _Bank:
    """``Bank`` arayüzü: skor + mesafe haritası, normal referans ve meta."""

    def __init__(self, model: PatchCoreModel, encoder_version: str):
        self.model = model
        self.reference_scores = list(model.reference_scores)
        self.meta = {**model.meta, "encoder": encoder_version, "bank_version": PATCHCORE_VERSION}

    @property
    def normal_reference_max(self) -> float:
        return max(self.reference_scores)

    def score(self, features: np.ndarray) -> tuple[float, np.ndarray]:
        return self.model.score(features)


class PatchCoreAnalyzer:
    def __init__(self, paths, candidate: str, thresholds: dict[str, dict[str, Any]],
                 bank_extras: dict[str, list[str]] | None = None):
        self.paths = paths
        self.candidate = candidate
        self.encoder = PatchCoreEncoder(CANDIDATES[candidate])
        self.thresholds = thresholds  # kategori → {"value", "source", ...}
        # DEC-018 §2: insan onaylı ek sağlam görüntüler (kategori → proje köküne göre yollar)
        self.bank_extras = bank_extras or {}
        self.guard = SplitGuard(load_locked_split(paths.split_file), paths.raw_root)
        self._banks: dict[str, _Bank] = {}

    def train_paths(self, category: str) -> list[Path]:
        fixtures = json.loads(self.paths.fixtures_file.read_text(encoding="utf-8"))
        excluded = {self.paths.raw_root / f["source_path"] for f in fixtures["fixtures"]}
        return [p for p in self.guard.research_paths(category, ("train",)) if p not in excluded]

    def bank_for(self, category: str,
                 progress: Callable[[int, int], None] | None = None) -> _Bank:
        if category not in self._banks:
            model = fit(category, self.train_paths(category), self.encoder,
                        self.paths.cache_dir, progress, extra_bank=self.extra_paths(category))
            self._banks[category] = _Bank(model, self.encoder.version)
        if progress:
            meta = self._banks[category].meta
            total = meta["n_bank_images"] + meta["n_reference_images"]
            progress(total, total)
        return self._banks[category]

    def extra_paths(self, category: str) -> tuple[Path, ...]:
        root = Path(self.paths.project_root)
        paths = tuple(root / p for p in self.bank_extras.get(category, []))
        for path in paths:  # final test görüntüsü bankaya asla girmez
            self.guard.assert_research_access(path)
        return paths

    def features(self, path: Path, variant: tuple[str, Callable] | None = None) -> np.ndarray:
        return features_for(self.encoder, path, self.paths.cache_dir, variant)

    def decision_threshold(self, category: str) -> dict[str, Any] | None:
        return self.thresholds.get(category)

    def render(self, original: Image.Image, grid: np.ndarray,
               scale_max: float) -> tuple[Image.Image, Image.Image]:
        from scipy.ndimage import gaussian_filter

        size = self.encoder.config.input_size
        upsampled = np.asarray(Image.fromarray(grid.astype(np.float32), mode="F").resize(
            (size, size), Image.BILINEAR), dtype=np.float32)
        smooth = gaussian_filter(upsampled, SMOOTH_SIGMA)
        full = np.asarray(Image.fromarray(smooth, mode="F").resize(original.size,
                                                                   Image.BILINEAR))
        heat = Image.fromarray(colorize(full, scale_max), mode="RGB")
        return heat, Image.blend(original.convert("RGB"), heat, OVERLAY_ALPHA)
