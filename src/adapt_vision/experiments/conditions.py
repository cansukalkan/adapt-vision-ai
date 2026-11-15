"""Kontrollü bozulmalar (koşullar) ve izinli veri dönüşümü (DEC-004).

- **Koşul:** ölçüm anında yalnız geliştirme görüntüsüne uygulanır. Görüntü kaynağının grup
  kimliğini taşır; final teste uygulanmaz.
- **Veri dönüşümü** (``illum_norm``): bir deney adayıdır; bankaya ve ölçülen görüntüye aynı
  biçimde uygulanır.

Hepsi deterministiktir: aynı girdi her zaman aynı çıktıyı verir.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

CONDITIONS_VERSION = "conditions-v1"


def apply_condition(image: Image.Image, spec: dict[str, Any] | None) -> Image.Image:
    rgb = image.convert("RGB")
    if spec is None:
        return rgb
    if spec["kind"] == "illumination":
        darker = ImageEnhance.Brightness(rgb).enhance(spec["brightness"])
        array = np.asarray(darker, dtype=np.float32) / 255.0
        return Image.fromarray((np.power(array, spec["gamma"]) * 255).clip(0, 255).astype(np.uint8))
    if spec["kind"] == "blur":
        return rgb.filter(ImageFilter.GaussianBlur(spec["sigma"]))
    raise ValueError(f"Bilinmeyen koşul türü: {spec['kind']}")


def illum_norm(image: Image.Image) -> Image.Image:
    """Gri dünya beyaz dengesi + %1–%99 kontrast germe."""
    array = np.asarray(image.convert("RGB"), dtype=np.float32)
    means = array.reshape(-1, 3).mean(axis=0)
    array = array * (means.mean() / np.maximum(means, 1e-6))
    low, high = np.percentile(array, 1), np.percentile(array, 99)
    stretched = (array - low) / max(high - low, 1e-6) * 255.0
    return Image.fromarray(stretched.clip(0, 255).astype(np.uint8))


DATA_TRANSFORMS = {"illum_norm": illum_norm}


def brightness_variants(image: Image.Image) -> list[tuple[str, Image.Image]]:
    """``d_bank_brightness_aug``: bankaya eklenen parlaklık kopyaları (yalnız train)."""
    rgb = image.convert("RGB")
    return [("b070", ImageEnhance.Brightness(rgb).enhance(0.7)),
            ("b130", ImageEnhance.Brightness(rgb).enhance(1.3))]
