"""Veri Uzmanı'nın gerçek kontrolleri (needs §6.1 "Yapısal/Görsel doğrulama").

Sıra: dosya var mı → parmak izi aynı mı → açılabiliyor mu → boyut doğru mu → kalite ölçümleri.
İlk üç kontrol başarısızsa zincir durur. Kalite uyarıları zinciri **durdurmaz**; yalnız
işaretlenir (needs §6.1: "kalite alarmı tek başına silme nedeni değil").

Eşikler ``quality_rules_v1``: 15 MVTec kategorisinin normal eğitim görüntülerinde ölçülen
aralığın dışına konmuş genel kurallardır. Veri sağlığı ve hata enjeksiyonu (ve deneyler) v1'de
kalır; böylece dondurulmuş sonuçlar yeniden üretilebilir.

**Vaka zinciri ``quality_rules_v2`` kullanır (PB-48).** Bulanıklık, kontrasta göre normalize
keskinlikle ve **ürün başına** kalibre edilmiş eşikle ölçülür (``configs/quality/blur_v2.json``,
``scripts/calibrate_blur_v2.py``). v1'in mutlak eşiği karanlık ama keskin görüntüyü "bulanık"
sayıyordu. Ölçünün ayırt etmediği üründe (ızgara) bulanıklık denetimi yapılmaz ve bu açıkça yazılır.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import numpy as np
from PIL import Image, UnidentifiedImageError

from adapt_vision.agents.tools import ToolResult
from adapt_vision.files import sha256_file

QUALITY_RULES_VERSION = "quality_rules_v1"  # veri sağlığı, hata enjeksiyonu, deneyler
CASE_QUALITY_RULES_VERSION = "quality_rules_v2"  # vaka zinciri (PB-48)
BLUR_V2_PATH = Path(__file__).resolve().parents[3] / "configs" / "quality" / "blur_v2.json"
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


def normalized_sharpness(measurements: dict[str, float]) -> float:
    """Kontrasta göre normalize keskinlik (PB-48). Görüntü karartılınca laplace varyansı ve
    kontrast birlikte düşer; oran büyük ölçüde korunur (koyu tonlarda yuvarlama yüzünden tam
    sabit değildir)."""
    return measurements["laplacian_variance"] / max(measurements["contrast_std"], 1.0) ** 2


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


@lru_cache(maxsize=1)
def _blur_calibration(path: Path = BLUR_V2_PATH) -> dict:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))["categories"]


def quality_flags_v2(measurements: dict[str, float],
                     category: str | None) -> tuple[list[str], dict]:
    """Vaka zinciri kalite kuralı: pozlama/kontrast v1 ile aynı; bulanıklık ürün başına (PB-48).

    Dönüş: (uyarılar, bulanıklık denetiminin ayrıntısı)."""
    flags = [f for f in quality_flags(measurements) if f != "blur_warning"]
    calibration = _blur_calibration().get(category or "")
    sharpness = normalized_sharpness(measurements)
    if calibration and calibration.get("reliable"):
        threshold = calibration["threshold"]
        if sharpness < threshold:
            flags.insert(0, "blur_warning")
        blur = {"checked": True, "normalized_sharpness": round(sharpness, 6),
                "threshold": round(threshold, 6)}
    else:
        blur = {"checked": False, "normalized_sharpness": round(sharpness, 6),
                "reason": "Bu üründe bulanıklık ölçüsü ayırt edici değil (kalibrasyon); "
                          "denetim yapılmadı."}
    return flags, blur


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
    except Image.DecompressionBombError as exc:  # aşırı büyük piksel sayısı: bellek saldırısı
        return ToolResult(False, "Görüntü reddedildi: piksel sayısı güvenli sınırın üstünde.",
                          {"reason": str(exc)}, "QUALITY_BLOCKED")
    except (UnidentifiedImageError, OSError) as exc:
        return ToolResult(False, "Görüntü açılamadı (bozuk dosya).", {"reason": str(exc)},
                          "QUALITY_BLOCKED")
    if size != (asset.width, asset.height):
        return ToolResult(False, "Görüntü boyutu kayıtlı boyutla uyuşmuyor.",
                          {"expected": [asset.width, asset.height], "actual": list(size)},
                          "ARTIFACT_MISMATCH")
    flags, blur = quality_flags_v2(measurements, getattr(asset, "category", None))
    if flags:
        summary = "Dosya sağlam; kalite uyarısı: " + ", ".join(FLAG_LABELS[f] for f in flags)
    else:
        summary = "Dosya sağlam, parmak izi doğru, kalite ölçümleri normal aralıkta."
    return ToolResult(
        True, summary,
        {"sha256_verified": True, "size": list(size), "mode": mode,
         "measurements": measurements, "blur_check": blur,
         "rules_version": CASE_QUALITY_RULES_VERSION},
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
    flags, blur = quality_flags_v2(measurements, getattr(asset, "category", None))
    summary = ("Kalite uyarısı: " + ", ".join(FLAG_LABELS[f] for f in flags) if flags
               else "Kalite ölçümleri normal aralıkta.")
    if not blur["checked"]:
        summary += " Bulanıklık bu üründe denetlenemedi (ölçü ayırt edici değil)."
    return ToolResult(True, summary, {"measurements": measurements, "blur_check": blur,
                                      "rules_version": CASE_QUALITY_RULES_VERSION},
                      flags=flags)
