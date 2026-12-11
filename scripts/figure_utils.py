# ruff: noqa: E501  (şekil metin kalıpları)
"""Şekil betikleri için ortak yardımcılar (make_category_grid.py, failure_analysis.py).

Isı haritası arayüzdekiyle aynı yolla üretilir: PatchCore mesafe ızgarası → girdi çözünürlüğü →
σ = 4 Gauss → orijinal boyut; renk ölçeği üst sınırı = karar eşiği × 2 (case_tools.REFERENCE_SCALE).
Final test görüntülerine erişim SplitGuard ile reddedilir.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from adapt_vision.config import get_settings

ROOT = get_settings().project_root
REFERENCE_SCALE = 2.0
NAMES = {"bottle": "Şişe", "cable": "Kablo", "capsule": "Kapsül", "carpet": "Halı", "grid": "Izgara",
         "hazelnut": "Fındık", "leather": "Deri", "metal_nut": "Metal somun", "pill": "Hap",
         "screw": "Vida", "tile": "Fayans", "toothbrush": "Diş fırçası", "transistor": "Transistör",
         "wood": "Ahşap", "zipper": "Fermuar"}


def thresholds() -> dict[str, float]:
    reg = json.loads((ROOT / "configs/models/registry.json").read_text(encoding="utf-8"))
    return {c: v["value"] for c, v in reg["versions"][reg["active"]]["thresholds"].items()}


@lru_cache(maxsize=1)
def analyzer():
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.vision.patchcore_case import PatchCoreAnalyzer

    return PatchCoreAnalyzer(analyzer_paths(get_settings()), "pc256",
                             {c: {"value": v} for c, v in thresholds().items()})


def score_and_overlay(path: Path, category: str) -> tuple[float, Image.Image, Image.Image]:
    """Dönüş: (skor, ısı haritası, orijinal üstüne bindirilmiş hâli)."""
    a = analyzer()
    a.guard.assert_research_access(path)  # final test → hata
    score, grid = a.bank_for(category).score(a.features(path))
    with Image.open(path) as im:
        original = im.convert("RGB")
    heat, overlay = a.render(original, grid, thresholds()[category] * REFERENCE_SCALE)
    return float(score), heat, overlay


def mask_for(path: Path) -> Image.Image | None:
    """MVTec ground-truth maskesi (sağlam görüntüde siyah)."""
    raw = analyzer().guard.raw_root
    parts = path.relative_to(raw).as_posix().split("/")
    with Image.open(path) as im:
        size = im.size
    if parts[2] == "good":
        return Image.new("L", size, 0)
    mask = raw / parts[0] / "ground_truth" / parts[2] / f"{Path(parts[3]).stem}_mask.png"
    if not mask.is_file():
        return None
    with Image.open(mask) as m:
        return m.convert("L")


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for name in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def tile(image: Image.Image, size: int) -> Image.Image:
    return image.convert("RGB").resize((size, size), Image.BILINEAR)


def mask_tile(mask: Image.Image, size: int) -> Image.Image:
    arr = np.asarray(mask.resize((size, size), Image.NEAREST)) > 0
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[arr] = (255, 255, 255)
    return Image.fromarray(rgb)


def caption(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, size: int = 13,
            fill=(242, 242, 242), bold: bool = False) -> None:
    draw.text(xy, text, fill=fill, font=font(size, bold))
