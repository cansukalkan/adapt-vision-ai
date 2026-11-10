"""Lisans sorunu olmayan küçük sentetik görüntü fixture'ları."""

from pathlib import Path

import numpy as np
from PIL import Image

LICENSE_TEXT = "Attribution-NonCommercial-ShareAlike 4.0 International\n\n(sentetik fixture)\n"


def write_png(path: Path, size: tuple[int, int] = (16, 16), value: int = 128) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.full((size[1], size[0]), value, dtype=np.uint8)).save(path)
    return path


def smooth_rgb(seed: int, size: tuple[int, int] = (32, 32)) -> np.ndarray:
    """Düşük frekanslı rastgele desen: dHash ile birbirinden ayırt edilebilir."""
    rng = np.random.default_rng(seed)
    coarse = Image.fromarray(rng.integers(0, 256, (4, 4, 3), dtype=np.uint8))
    return np.asarray(coarse.resize(size, Image.Resampling.BILINEAR))


def write_rgb(path: Path, size: tuple[int, int] = (32, 32), seed: int = 0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(smooth_rgb(seed, size)).save(path)
    return path


def write_mask(
    path: Path, size: tuple[int, int] = (32, 32), box: tuple[int, int, int, int] = (4, 4, 12, 12)
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.zeros((size[1], size[0]), dtype=np.uint8)
    x0, y0, x1, y1 = box
    arr[y0:y1, x0:x1] = 255
    Image.fromarray(arr, mode="L").save(path)
    return path


def make_mvtec_tree(root: Path) -> Path:
    """MVTec AD dizin düzenini taklit eden minik ağaç (görüntüler birbirinden farklı)."""
    seed = iter(range(1000))
    bottle = root / "bottle"
    for i in range(3):
        write_rgb(bottle / "train" / "good" / f"{i:03d}.png", (20, 10), next(seed))
    for i in range(2):
        write_rgb(bottle / "test" / "good" / f"{i:03d}.png", (20, 10), next(seed))
        write_rgb(bottle / "test" / "broken_large" / f"{i:03d}.png", (20, 10), next(seed))
        write_mask(bottle / "ground_truth" / "broken_large" / f"{i:03d}_mask.png", (20, 10))
    write_rgb(bottle / "test" / "crack" / "000.png", (20, 10), next(seed))  # maskesiz
    nut = root / "metal_nut"
    for i in range(2):
        write_rgb(nut / "train" / "good" / f"{i:03d}.png", (16, 16), next(seed))
        write_rgb(nut / "test" / "bent" / f"{i:03d}.png", (16, 16), next(seed))
    write_mask(nut / "ground_truth" / "bent" / "000_mask.png", (16, 16))
    (root / "license").mkdir()
    (root / "license" / "LICENSE.txt").write_text("license text", encoding="utf-8")
    (root / "readme.txt").write_text("not a category", encoding="utf-8")
    (root / "license.txt").write_text(LICENSE_TEXT, encoding="utf-8")
    return root
