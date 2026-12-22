"""Görsel Analist'in aracı: bir görüntüyü kategorisinin normal bankasıyla karşılaştırır.

Banka yalnız split'in ``train`` bölmesindeki görüntülerden kurulur. Demo görüntüleri
bankaya **girmez**; aksi hâlde demo görüntüsü kendisiyle karşılaştırılmış olurdu.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.data.split_lock import load_locked_split
from adapt_vision.vision.bank import DEFAULT_BANK_CONFIG, Bank, BankConfig, build_bank
from adapt_vision.vision.encoder import Encoder
from adapt_vision.vision.heatmap import render, to_original_coordinates

REFERENCE_SCALE = 2.0  # renk ölçeği üst sınırı = normal referans aralığı × 2


@dataclass(frozen=True)
class AnalyzerPaths:
    project_root: Path
    raw_root: Path  # data/raw/mvtec_ad
    split_file: Path
    fixtures_file: Path
    cache_dir: Path
    artifacts_dir: Path
    # Vaka galerisi (isteğe bağlı): yalnız köken eşlemesi için; banka/deney hariç tutmasına girmez.
    gallery_file: Path | None = None

    @classmethod
    def from_settings(cls, settings) -> AnalyzerPaths:
        """Projenin standart yerleşimi (worker, CLI ve model kaydı aynı yolları kullanır)."""
        root = settings.project_root
        return cls(project_root=root, raw_root=settings.raw_root / "mvtec_ad",
                   split_file=settings.locked_split_file,  # kilitli split zorunlu (DEC-003)
                   fixtures_file=root / "demo" / "fixtures" / "fixtures.json",
                   cache_dir=root / "cache", artifacts_dir=root / "artifacts",
                   gallery_file=root / "demo" / "gallery" / "gallery.json")


class Analyzer:
    def __init__(self, paths: AnalyzerPaths, config: BankConfig = DEFAULT_BANK_CONFIG,
                 encoder: Encoder | None = None):
        self.paths = paths
        self.config = config
        self._encoder = encoder
        self._banks: dict[str, Bank] = {}
        # Kilitli split zorunludur: taslakla veya değiştirilmiş split'le model çalışmaz.
        self.guard = SplitGuard(load_locked_split(paths.split_file), paths.raw_root)

    @property
    def encoder(self) -> Encoder:
        if self._encoder is None:
            self._encoder = Encoder()
        return self._encoder

    def train_paths(self, category: str) -> list[Path]:
        """Bankaya girebilecek görüntüler: yalnız kilitli split'in ``train`` bölmesi, demo hariç."""
        fixtures = json.loads(self.paths.fixtures_file.read_text(encoding="utf-8"))
        excluded = {self.paths.raw_root / f["source_path"] for f in fixtures["fixtures"]}
        return [p for p in self.guard.research_paths(category, ("train",)) if p not in excluded]

    def bank_for(self, category: str,
                 progress: Callable[[int, int], None] | None = None) -> Bank:
        if category not in self._banks:
            self._banks[category] = build_bank(category, self.train_paths(category), self.encoder,
                                               self.paths.cache_dir, self.config, progress)
        elif progress:
            meta = self._banks[category].meta
            total = meta["n_bank_images"] + meta["n_reference_images"]
            progress(total, total)
        return self._banks[category]

    def score_map(self, image_path: Path, category: str, out_size: int) -> tuple[float, np.ndarray]:
        """Ölçüm için: dosya yazmadan skor ve ``out_size``×``out_size`` mesafe haritası."""
        self.guard.assert_research_access(image_path)
        bank = self.bank_for(category)
        with Image.open(image_path) as image:
            features, box = self.encoder.extract(image.convert("RGB"))
        score, grid = bank.score(features)
        full = to_original_coordinates(grid, box)
        resized = Image.fromarray(full, mode="F").resize((out_size, out_size), Image.BILINEAR)
        return score, np.asarray(resized, dtype=np.float32)

    def analyze(self, image_path: Path, category: str,
                progress: Callable[[int, int], None] | None = None) -> dict[str, Any]:
        self.guard.assert_research_access(image_path)  # final test görüntüsü analiz edilmez
        bank = self.bank_for(category, progress)
        with Image.open(image_path) as image:
            original = image.convert("RGB")
        features, box = self.encoder.extract(original)
        score, grid = bank.score(features)
        reference = bank.normal_reference_max
        heat, overlay = render(original, grid, box, reference * REFERENCE_SCALE)
        stem = f"{uuid.uuid4().hex[:12]}"
        out_dir = self.paths.artifacts_dir / "heatmaps"
        out_dir.mkdir(parents=True, exist_ok=True)
        heat_path, overlay_path = out_dir / f"{stem}_heat.png", out_dir / f"{stem}_overlay.png"
        heat.save(heat_path)
        overlay.save(overlay_path)
        root = self.paths.project_root
        return {
            "score": round(score, 4),
            "normal_reference_max": round(reference, 4),
            "reference_scores": [round(s, 4) for s in bank.reference_scores],
            "heatmap_uri": heat_path.relative_to(root).as_posix(),
            "overlay_uri": overlay_path.relative_to(root).as_posix(),
            "model_version": f"{bank.meta['encoder']}+{bank.meta['bank_version']}",
            "bank": bank.meta,
            "grid_max_position": [int(i) for i in divmod(int(grid.argmax()), grid.shape[1])],
        }
