"""PB-48: bulanıklık kuralı v2'nin ürün başına kalibrasyonu ve ayrı örneklemde sınanması.

Ölçü: kontrasta göre normalize keskinlik = laplace varyansı / kontrast_std². Görüntü karartılınca
iki büyüklük birlikte düşer ve oran büyük ölçüde korunur. Bu yüzden karanlık ama keskin görüntü
artık "bulanık" sayılmaz (v1'in hatası).

Yalnız **train** görüntüleri kullanılır. Bulanık örnekler, hata enjeksiyonuyla aynı dönüşümle
üretilir: GaussianBlur(max(6, genişlik // 40)).

- Kalibrasyon örneklemi (seed A): eşik = temiz/karanlık görüntülerin en küçük oranı ile bulanık
  görüntülerin en büyük oranının geometrik ortası. İki küme çakışıyorsa ürün için kural
  "güvenilir değil" işaretlenir.
- Sınama örneklemi (seed B, farklı görüntüler): yanlış uyarı (temiz, karanlık) ve yakalama
  (bulanık) oranları raporlanır.

Çıktı: configs/quality/blur_v2.json
Çalıştırma: uv run python scripts/calibrate_blur_v2.py
"""

from __future__ import annotations

import json
import math
import random
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

from adapt_vision.agents.data_checks import measure_quality, normalized_sharpness
from adapt_vision.config import get_settings
from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.data.split_lock import load_locked_split

OUT = Path(__file__).resolve().parents[1] / "configs" / "quality" / "blur_v2.json"
CATEGORIES = ["bottle", "cable", "capsule", "carpet", "grid", "hazelnut", "leather", "metal_nut",
              "pill", "screw", "tile", "toothbrush", "transistor", "wood", "zipper"]
PER_SAMPLE = 25
DARK_FACTOR = 0.12  # demo/derived karanlık kopyalarla aynı


def variants(path: Path) -> dict[str, float]:
    with Image.open(path) as image:
        rgb = image.convert("RGB")
    blurred = rgb.filter(ImageFilter.GaussianBlur(max(6, rgb.width // 40)))
    return {"clean": normalized_sharpness(measure_quality(rgb)),
            "dark": normalized_sharpness(measure_quality(
                ImageEnhance.Brightness(rgb).enhance(DARK_FACTOR))),
            "blurred": normalized_sharpness(measure_quality(blurred))}


def main() -> None:
    settings = get_settings()
    guard = SplitGuard(load_locked_split(settings.locked_split_file),
                       settings.raw_root / "mvtec_ad")
    result = {}
    for category in CATEGORIES:
        paths = sorted(guard.research_paths(category, ("train",)))
        random.Random(20261202).shuffle(paths)
        calib, test = paths[:PER_SAMPLE], paths[PER_SAMPLE:2 * PER_SAMPLE]
        cal = [variants(p) for p in calib]
        low_ok = min(min(v["clean"], v["dark"]) for v in cal)
        high_blur = max(v["blurred"] for v in cal)
        reliable = low_ok > high_blur
        threshold = math.sqrt(low_ok * high_blur) if reliable else None
        entry = {"reliable": reliable, "threshold": threshold,
                 "calibration": {"n": len(cal), "min_clean_or_dark": round(low_ok, 6),
                                 "max_blurred": round(high_blur, 6)}}
        if reliable:
            ev = [variants(p) for p in test]
            entry["held_out"] = {
                "n": len(ev),
                "false_alarm_clean": sum(v["clean"] < threshold for v in ev) / len(ev),
                "false_alarm_dark": sum(v["dark"] < threshold for v in ev) / len(ev),
                "detected_blurred": sum(v["blurred"] < threshold for v in ev) / len(ev),
            }
        result[category] = entry
        held = entry.get("held_out")
        print(f"{category:11} güvenilir={reliable!s:5} eşik={threshold or 0:.5f} "
              + (f"sınama: temiz yanlış {held['false_alarm_clean']:.0%}, karanlık yanlış "
                 f"{held['false_alarm_dark']:.0%}, bulanık yakalama {held['detected_blurred']:.0%}"
                 if held else "— ölçü bu üründe ayırt etmiyor"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "rules_version": "quality_rules_v2", "decision": "PB-48",
        "measure": "laplacian_variance / max(contrast_std, 1)^2 (kontrasta göre normalize)",
        "blur_transform": "GaussianBlur(max(6, width // 40)) — hata enjeksiyonuyla aynı",
        "dark_factor": DARK_FACTOR, "split": "yalnız train; kalibrasyon ve sınama ayrı örneklem",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "categories": result}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nYazıldı: {OUT}")


if __name__ == "__main__":
    main()
