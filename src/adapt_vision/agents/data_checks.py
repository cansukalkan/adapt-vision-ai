"""Veri Uzmanı'nın gerçek kontrolleri (needs §6.1 "Yapısal/Görsel doğrulama").

Sıra: dosya var mı → parmak izi aynı mı → açılabiliyor mu → boyut doğru mu → kalite ölçümleri.
İlk üç kontrol başarısızsa zincir durur. Kalite uyarıları zinciri **durdurmaz**; yalnız
işaretlenir (needs §6.1: "kalite alarmı tek başına silme nedeni değil").

Eşikler ``quality_rules_v1``: 15 MVTec kategorisinin normal eğitim görüntülerinde ölçülen
aralığın dışına konmuş genel kurallardır. Kategoriye göre referans eşikler S3'te gelecek.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

import numpy as np
from PIL import Image, UnidentifiedImageError

from adapt_vision.agents.tools import ToolResult
from adapt_vision.files import sha256_file

QUALITY_RULES_VERSION = "quality_rules_v1"
BLUR_LAPLACIAN_MIN = 8.0  # normal en düşük 12,1 (pill); güçlü bulanık en yüksek 6,2
UNDEREXPOSED_MEAN = 15.0
OVEREXPOSED_MEAN = 240.0
LOW_CONTRAST_STD = 4.0
MEASURE_SIZE = 512

FLAG_LABELS = {
    "blur_warning": "bulanıklık uyarısı",
    "underexposed": "çok karanlık",
    "overexposed": "çok parlak",
    "low_contrast": "düşük kontrast",
}


class _AssetLike(Protocol):
    raw_uri: str
    sha256: str
    width: int
    height: int


def measure_quality(image: Image.Image) -> dict[str, float]:
    gray = np.asarray(image.convert("L").resize((MEASURE_SIZE, MEASURE_SIZE)), dtype=np.float32)
    laplacian = (-4 * gray[1:-1, 1:-1] + gray[:-2, 1:-1] + gray[2:, 1:-1]
                 + gray[1:-1, :-2] + gray[1:-1, 2:])
    return {
        "laplacian_variance": round(float(laplacian.var()), 3),
        "mean_brightness": round(float(gray.mean()), 3),
        "contrast_std": round(float(gray.std()), 3),
    }


def quality_flags(measurements: dict[str, float]) -> list[str]:
    flags = []
    if measurements["laplacian_variance"] < BLUR_LAPLACIAN_MIN:
        flags.append("blur_warning")
    if measurements["mean_brightness"] < UNDEREXPOSED_MEAN:
        flags.append("underexposed")
    if measurements["mean_brightness"] > OVEREXPOSED_MEAN:
        flags.append("overexposed")
    if measurements["contrast_std"] < LOW_CONTRAST_STD:
        flags.append("low_contrast")
    return flags


def check_asset(project_root: Path, asset: _AssetLike) -> ToolResult:
    path = project_root / asset.raw_uri
    if not path.is_file():
        return ToolResult(False, "Görüntü dosyası diskte bulunamadı.",
                          {"path": asset.raw_uri}, "ARTIFACT_MISMATCH")
    actual = sha256_file(path)
    if actual != asset.sha256:
        return ToolResult(False, "Dosyanın parmak izi kayıtlı olanla uyuşmuyor; dosya değişmiş.",
                          {"expected_sha256": asset.sha256, "actual_sha256": actual},
                          "ARTIFACT_MISMATCH")
    try:
        with Image.open(path) as image:
            image.load()
            size = image.size
            mode = image.mode
            measurements = measure_quality(image)
    except (UnidentifiedImageError, OSError) as exc:
        return ToolResult(False, "Görüntü açılamadı (bozuk dosya).", {"reason": str(exc)},
                          "QUALITY_BLOCKED")
    if size != (asset.width, asset.height):
        return ToolResult(False, "Görüntü boyutu kayıtlı boyutla uyuşmuyor.",
                          {"expected": [asset.width, asset.height], "actual": list(size)},
                          "ARTIFACT_MISMATCH")
    flags = quality_flags(measurements)
    if flags:
        summary = "Dosya sağlam; kalite uyarısı: " + ", ".join(FLAG_LABELS[f] for f in flags)
    else:
        summary = "Dosya sağlam, parmak izi doğru, kalite ölçümleri normal aralıkta."
    return ToolResult(
        True, summary,
        {"sha256_verified": True, "size": list(size), "mode": mode,
         "measurements": measurements, "rules_version": QUALITY_RULES_VERSION},
        flags=flags,
    )


def check_integrity(project_root: Path, asset: _AssetLike) -> ToolResult:
    """Bütünlük Denetçisi: dosya var mı, parmak izi, açılabilirlik ve boyut (engelleyici)."""
    result = check_asset(project_root, asset)
    if not result.ok:
        return result
    return ToolResult(True, "Dosya sağlam: parmak izi doğru, açılıyor, boyut kayıtla aynı.",
                      {"sha256_verified": True, "size": result.output["size"],
                       "mode": result.output["mode"]})


def check_quality(project_root: Path, asset: _AssetLike) -> ToolResult:
    """Kalite Ölçümcüsü: bulanıklık, pozlama, kontrast. Uyarılar zinciri durdurmaz."""
    with Image.open(project_root / asset.raw_uri) as image:
        measurements = measure_quality(image)
    flags = quality_flags(measurements)
    summary = ("Kalite uyarısı: " + ", ".join(FLAG_LABELS[f] for f in flags) if flags
               else "Kalite ölçümleri normal aralıkta.")
    return ToolResult(True, summary, {"measurements": measurements,
                                      "rules_version": QUALITY_RULES_VERSION}, flags=flags)
