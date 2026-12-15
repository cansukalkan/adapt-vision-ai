"""Görüntü Bekçisi (DEC-021 §A): "bu, bu ürünün normal bir çekimi mi?" ve "eğitim kopyası mı?".

Eğitimsiz ve CPU'da çalışır; PatchCore'un önbellekteki parça özelliklerini kullanır.

- Gömme: parça özelliklerinin ortalaması ⊕ standart sapması.
- OOD skoru: ``train`` gömmelerine Mahalanobis uzaklığı (Ledoit–Wolf kovaryansı).
- Ezber skoru: en yakın ``train`` gömmesine Öklid uzaklığı.

Eşikler ``dev_search``te bir kez belirlenir (``configs/models/image_guard.json``): her ürün için
``dev_search`` medyanına göre oran; OOD oranı > M* → ``ood``, ezber oranı < N* → ``memorized``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import numpy as np

GUARD_VERSION = "image_guard_v1"
CONFIG_PATH = Path("configs") / "models" / "image_guard.json"


def embed(features: np.ndarray) -> np.ndarray:
    """Parça özellikleri (P × D) → görüntü gömmesi (2D): ortalama ⊕ standart sapma."""
    f = np.asarray(features, dtype=np.float64)
    return np.concatenate([f.mean(axis=0), f.std(axis=0)])


class CategoryStats:
    """Bir ürünün ``train`` gömmeleri: ortalama, büzülmüş kesinlik matrisi, gömmeler."""

    def __init__(self, mean: np.ndarray, precision: np.ndarray, train: np.ndarray):
        self.mean, self.precision, self.train = mean, precision, train

    @classmethod
    def fit(cls, embeddings: np.ndarray) -> CategoryStats:
        from sklearn.covariance import LedoitWolf

        x = np.asarray(embeddings, dtype=np.float64)
        lw = LedoitWolf().fit(x)
        return cls(lw.location_, lw.precision_, x)

    def ood(self, e: np.ndarray) -> float:
        d = np.asarray(e, dtype=np.float64) - self.mean
        return float(np.sqrt(max(d @ self.precision @ d, 0.0)))

    def nearest(self, e: np.ndarray) -> float:
        return float(np.sqrt(((self.train - np.asarray(e, dtype=np.float64)) ** 2).sum(1)).min())

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.npz")
        np.savez(tmp, mean=self.mean, precision=self.precision.astype(np.float32),
                 train=self.train.astype(np.float32))
        tmp.replace(path)

    @classmethod
    def load(cls, path: Path) -> CategoryStats:
        with np.load(path) as z:
            return cls(z["mean"], z["precision"].astype(np.float64), z["train"].astype(np.float64))


class ImageGuard:
    """Vaka zinciri için bekçi. ``features(path)`` PatchCore özelliklerini (önbellekten) döner."""

    def __init__(self, features: Callable[[Path], np.ndarray],
                 train_paths: Callable[[str], Iterable[Path]], cache_dir: Path,
                 encoder_version: str, config_path: Path | None = None):
        self.features = features
        self.train_paths = train_paths
        self.cache_dir = Path(cache_dir) / "image_guard" / encoder_version
        self.config_path = config_path
        self._stats: dict[str, CategoryStats] = {}
        self._config: dict[str, Any] | None = None

    @property
    def config(self) -> dict[str, Any] | None:
        if self._config is None and self.config_path and self.config_path.is_file():
            self._config = json.loads(self.config_path.read_text(encoding="utf-8"))
        return self._config

    def stats(self, category: str) -> CategoryStats:
        if category not in self._stats:
            paths = sorted(Path(p) for p in self.train_paths(category))
            key = hashlib.sha256("\n".join(p.as_posix() for p in paths).encode()).hexdigest()[:16]
            target = self.cache_dir / f"{category}_{key}.npz"
            if target.is_file():
                self._stats[category] = CategoryStats.load(target)
            else:
                stats = CategoryStats.fit(np.stack([embed(self.features(p)) for p in paths]))
                stats.save(target)
                self._stats[category] = stats
        return self._stats[category]

    def raw(self, path: Path, category: str) -> dict[str, float]:
        stats = self.stats(category)
        e = embed(self.features(path))
        return {"ood": stats.ood(e), "nearest": stats.nearest(e)}

    def check(self, path: Path, category: str) -> dict[str, Any]:
        """Bayraklar: ``ood`` (normal çekime benzemiyor), ``memorized`` (eğitim kopyası)."""
        cfg = self.config
        cat = (cfg or {}).get("categories", {}).get(category)
        if not cfg or not cat:
            return {"checked": False, "flags": [], "version": GUARD_VERSION,
                    "reason": "Bekçi eşikleri bu ürün için kalibre edilmedi."}
        raw = self.raw(path, category)
        ood_ratio = raw["ood"] / cat["median_ood"]
        memo_ratio = raw["nearest"] / cat["median_nearest"]
        flags = []
        if ood_ratio > cfg["ood_threshold"]:
            flags.append("ood")
        if memo_ratio < cfg["memo_threshold"]:
            flags.append("memorized")
        return {"checked": True, "flags": flags, "version": GUARD_VERSION,
                "ood_ratio": round(ood_ratio, 4), "memo_ratio": round(memo_ratio, 4),
                "ood_threshold": cfg["ood_threshold"], "memo_threshold": cfg["memo_threshold"]}
