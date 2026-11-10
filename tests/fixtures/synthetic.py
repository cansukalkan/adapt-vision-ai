"""Lisans sorunu olmayan küçük sentetik görüntü fixture'ları."""

from pathlib import Path

import numpy as np
from PIL import Image


def write_png(path: Path, size: tuple[int, int] = (16, 16), value: int = 128) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.full((size[1], size[0]), value, dtype=np.uint8)).save(path)
    return path


def make_mvtec_tree(root: Path) -> Path:
    """MVTec AD dizin düzenini taklit eden minik ağaç."""
    for i in range(3):
        write_png(root / "bottle" / "train" / "good" / f"{i:03d}.png", size=(20, 10))
    for i in range(2):
        write_png(root / "bottle" / "test" / "good" / f"{i:03d}.png", size=(20, 10))
        write_png(root / "bottle" / "test" / "broken_large" / f"{i:03d}.png", size=(20, 10))
        write_png(root / "bottle" / "ground_truth" / "broken_large" / f"{i:03d}_mask.png")
    write_png(root / "bottle" / "test" / "crack" / "000.png", size=(20, 10))  # maskesiz
    for i in range(2):
        write_png(root / "metal_nut" / "train" / "good" / f"{i:03d}.png")
        write_png(root / "metal_nut" / "test" / "bent" / f"{i:03d}.png")
    write_png(root / "metal_nut" / "ground_truth" / "bent" / "000_mask.png")
    (root / "license").mkdir()
    (root / "license" / "LICENSE.txt").write_text("license text", encoding="utf-8")
    (root / "readme.txt").write_text("not a category", encoding="utf-8")
    return root
