"""Isı haritası: 14×14 mesafe haritasını orijinal görüntü koordinatlarına taşır ve boyar.

Renk ölçeği sabittir: 0 → mavi, normal referans aralığının iki katı → kırmızı. Böylece farklı
görüntülerin haritaları aynı ölçekte karşılaştırılabilir ve normal görüntü "her yeri kırmızı"
görünmez.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

from adapt_vision.vision.encoder import Letterbox

OVERLAY_ALPHA = 0.45

# (konum, R, G, B): mavi → camgöbeği → sarı → kırmızı
_STOPS = np.array([
    [0.00, 30, 60, 200],
    [0.35, 40, 190, 220],
    [0.65, 250, 220, 50],
    [1.00, 220, 30, 30],
], dtype=np.float32)


def to_original_coordinates(grid: np.ndarray, box: Letterbox) -> np.ndarray:
    """Kare tuval üzerindeki haritayı büyütüp letterbox dolgusunu keser."""
    side_map = Image.fromarray(grid.astype(np.float32), mode="F").resize(
        (box.side, box.side), Image.BILINEAR)
    full = np.asarray(side_map, dtype=np.float32)
    return full[box.top: box.top + box.height, box.left: box.left + box.width]


def colorize(values: np.ndarray, scale_max: float) -> np.ndarray:
    normalized = np.clip(values / max(scale_max, 1e-6), 0.0, 1.0)
    rgb = np.empty((*normalized.shape, 3), dtype=np.float32)
    for channel in range(3):
        rgb[..., channel] = np.interp(normalized, _STOPS[:, 0], _STOPS[:, channel + 1])
    return rgb.astype(np.uint8)


def render(original: Image.Image, grid: np.ndarray, box: Letterbox,
           scale_max: float) -> tuple[Image.Image, Image.Image]:
    """Dönüş: (yalnız ısı haritası, orijinal görüntüyle üst üste bindirilmiş hâli)."""
    values = to_original_coordinates(grid, box)
    heat = Image.fromarray(colorize(values, scale_max), mode="RGB")
    overlay = Image.blend(original.convert("RGB"), heat, OVERLAY_ALPHA)
    return heat, overlay
