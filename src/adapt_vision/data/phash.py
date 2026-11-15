"""Yakın tekrar ölçüsü: neredeyse aynı fotoğrafları bulmak için küçük gri görüntü karşılaştırması.

SHA-256 tek bir bayt değişse bile tamamen değişir. Burada her görüntü 64×64 gri hâle getirilir,
ortalaması ve sapması eşitlenir (parlaklık/kontrast farkı önemsizleşir). İki görüntünün
uzaklığı piksel başına ortalama mutlak farktır.

**Neden sabit eşik yok?** Endüstriyel nesne fotoğrafları aynı açı ve arka planla çekilir;
farklı iki kapsül bile birbirine çok benzer. İlk sürümde kullanılan kaba 9×8 dHash bütün
kapsülleri "aynı" saymıştı (Sprint 3 bulgusu). Dokularda ise JPEG gürültüsü kopyaların bile
uzaklığını artırır. Bu yüzden eşik **kategori başına** ayarlanır: o kategorinin eğitim
görüntülerine zararsız bir kopyalama (parlaklık ×1,04 + JPEG %90) uygulanır ve oluşan en
büyük uzaklığın 2 katı eşik olur.
"""

from __future__ import annotations

import io
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance
from sklearn.metrics import pairwise_distances

HASH_VERSION = "near_dup_v2-gray64-mad-selfcal2x"
THUMB = 64
CALIBRATION_IMAGES = 20
CALIBRATION_FACTOR = 2.0


def thumbnail_vector(image: Image.Image) -> np.ndarray:
    gray = np.asarray(image.convert("L").resize((THUMB, THUMB), Image.BILINEAR), dtype=np.float32)
    return ((gray - gray.mean()) / (gray.std() + 1e-6)).ravel()


def benign_copy(image: Image.Image) -> Image.Image:
    buffer = io.BytesIO()
    ImageEnhance.Brightness(image.convert("RGB")).enhance(1.04).save(buffer, "JPEG", quality=90)
    buffer.seek(0)
    return Image.open(buffer).convert("RGB")


def distance(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.abs(a - b).mean())


def pairwise(vectors: np.ndarray) -> np.ndarray:
    """Bütün çiftlerin uzaklık matrisi (parça parça hesaplanır, bellek dostu)."""
    return pairwise_distances(vectors, metric="manhattan", n_jobs=1) / vectors.shape[1]


def calibrate_threshold(paths: list[Path], seed: int = 20261116) -> dict[str, float]:
    chosen = random.Random(seed).sample(paths, min(CALIBRATION_IMAGES, len(paths)))
    copies = []
    for path in chosen:
        with Image.open(path) as image:
            rgb = image.convert("RGB")
        copies.append(distance(thumbnail_vector(rgb), thumbnail_vector(benign_copy(rgb))))
    worst = max(copies) if copies else 0.0
    return {"threshold": round(worst * CALIBRATION_FACTOR, 5), "max_copy_distance": round(worst, 5),
            "calibration_images": len(chosen)}
