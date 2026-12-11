# ruff: noqa: E501  (şekil metin kalıpları)
"""Ön işleme "önce / sonra" şekli: ham görüntü → etkin ön işleme → kapalı seçenekler → normalizasyon;
alt satırda bellek bankası artırması örnekleri. Kod: src/adapt_vision/vision/preprocessing.py.

Görüntüler vaka galerisinden (dev_search). Çalıştırma: uv run python scripts/preprocessing_figure.py
Çıktı: docs/results/figures/preprocessing_steps.png, frontend/public/figures/preprocessing_steps.jpg
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figure_utils import ROOT, caption  # noqa: E402

from adapt_vision.vision.preprocessing import (  # noqa: E402
    AUGMENTATIONS,
    PreprocessConfig,
    load_config,
    resized_rgb,
    to_array,
)

T = 180
GAP = 10
BG, FG, MUTED = (26, 26, 26), (242, 242, 242), (160, 160, 160)
RAW = ROOT / "data" / "raw" / "mvtec_ad"
EXAMPLES = [("screw", "screw/test/scratch_head/003.png", "Vida (gri)"),
            ("hazelnut", "hazelnut/test/cut/007.png", "Fındık (renkli)"),
            ("tile", "tile/test/crack/004.png", "Fayans (doku)")]


def normalized_view(image: Image.Image, config: PreprocessConfig) -> Image.Image:
    """Normalize edilmiş diziyi görünür kılar: her kanal −2,5…+2,5 aralığından 0–255'e."""
    x = to_array(image, config)
    view = np.clip((x + 2.5) / 5.0, 0, 1).transpose(1, 2, 0)
    return Image.fromarray((view * 255).astype(np.uint8), "RGB")


def show(im: Image.Image) -> Image.Image:
    return im.convert("RGB").resize((T, T), Image.BILINEAR)


def assert_not_final(rel: str) -> None:
    """Şekle final_test görüntüsü giremez (kilitli split)."""
    import json

    split = json.loads((ROOT / "manifests" / "split_v1.json").read_text(encoding="utf-8"))
    part = {r["image_path"]: r["split"] for r in split["assignments"]}.get(rel)
    if part == "final_test":
        raise SystemExit(f"{rel} final_test görüntüsü; şekilde kullanılamaz.")


def main() -> None:
    for _c, rel, _l in EXAMPLES:
        assert_not_final(rel)
    assert_not_final("tile/train/good/000.png")
    active = load_config("patchcore_v3")
    columns = ["Ham görüntü", f"Etkin: RGB + {active.input_size}×{active.input_size}",
               "Kenar doldurma (kapalı)*", "Merkez kırpma 0,875 (kapalı)", "ImageNet normalize**"]
    label_w = 150
    width = label_w + len(columns) * (T + GAP) + GAP
    height = 60 + len(EXAMPLES) * (T + 46) + 70 + T + 80
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    caption(draw, (GAP, 10), "Ön işleme hattı: önce ve sonra", 18, FG, bold=True)
    for i, name in enumerate(columns):
        caption(draw, (label_w + GAP + i * (T + GAP), 40), name, 12, MUTED, bold=True)
    y = 60
    for _category, rel, label in EXAMPLES:
        with Image.open(RAW / rel) as raw:
            raw.load()
            original = raw
            mode, size = raw.mode, raw.size
            wide = raw.crop((0, raw.height // 5, raw.width, raw.height * 4 // 5))  # kare olmayan örnek
            tiles = [
                original,
                resized_rgb(original, active),
                resized_rgb(wide, PreprocessConfig(input_size=active.input_size, pad_to_square=True)),
                resized_rgb(original, PreprocessConfig(input_size=active.input_size, center_crop=0.875)),
                normalized_view(original, active),
            ]
        for c, t in enumerate(tiles):
            canvas.paste(show(t), (label_w + GAP + c * (T + GAP), y))
        caption(draw, (GAP, y + 6), label, 15, FG, bold=True)
        caption(draw, (GAP, y + 30), f"{size[0]}×{size[1]} · {mode}", 12, MUTED)
        caption(draw, (GAP, y + 50), "→ 3 × 256 × 256", 12, MUTED)
        caption(draw, (GAP, y + 68), "  float32", 12, MUTED)
        y += T + 46
    caption(draw, (GAP, y), "Bellek bankası artırması (yalnız train görüntülerine; fayans: yönsüz doku)", 14, FG, bold=True)
    y += 26
    with Image.open(RAW / "tile/train/good/000.png") as good:
        good.load()
        augs = [("orijinal", good)] + [(n, AUGMENTATIONS[n](good)) for n in ("hflip", "vflip", "rot90")]
    for c, (name, im) in enumerate(augs):
        x = label_w + GAP + c * (T + GAP)
        canvas.paste(show(im), (x, y))
        caption(draw, (x, y + T + 4), name, 12, MUTED)
    caption(draw, (GAP, y + 6), "Fayans", 15, FG, bold=True)
    caption(draw, (GAP, y + 30), "vida, transistör,", 12, MUTED)
    caption(draw, (GAP, y + 48), "metal somun: yok", 12, MUTED)
    caption(draw, (GAP, height - 26), "* kare olmayan bir kesit üzerinde gösterildi · ** normalize dizi görünür olsun diye −2,5…+2,5 → 0–255 · kapalı adımlar yalnız gösterim için · MVTec AD, CC BY-NC-SA 4.0", 11, MUTED)
    out = ROOT / "docs/results/figures/preprocessing_steps.png"
    canvas.save(out, optimize=True)
    web = ROOT / "frontend/public/figures/preprocessing_steps.jpg"
    canvas.save(web, quality=86, optimize=True)
    print(f"Yazıldı: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
