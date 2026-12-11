"""Görüntü ön işleme hattı: tek yer, yapılandırmadan aç / kapa (Öncelik 3).

MVTec AD **ham PNG görüntüler** olarak gelir (700–1024 piksel kare; çoğu RGB, bazıları gri).
Hazır gelen yalnız şunlardır: resmî train/test ayrımı ve kusurlu test görüntülerinin piksel
maskeleri. Aşağıdaki her adım bu projede eklenmiştir:

1. **RGB'ye çevirme:** gri görüntüler (ızgara, vida, fermuar) 3 kanala çoğaltılır; ağ 3 kanal ister.
2. **Kenar doldurma (isteğe bağlı):** kare olmayan görüntü siyah kenarla kareye tamamlanır
   (en-boy oranı korunur). MVTec görüntüleri zaten kare olduğundan v3'te kapalıdır.
3. **Merkez kırpma (isteğe bağlı):** önce ``girdi / oran`` boyutuna büyütülür, ortadan ``girdi``
   kadar kesilir. Kenardaki kusurları kesebileceği için v3'te kapalıdır.
4. **Yeniden boyutlandırma:** bilineer, ``input_size × input_size`` (v3: 256).
5. **ImageNet normalizasyonu:** [0, 1] ölçeği, sonra kanal başına (x − ortalama) / std; omurga
   (WideResNet-50-2) ImageNet istatistikleriyle eğitildiği için zorunludur.

Varsayılan yapılandırma (``configs/preprocessing/patchcore_v3.json``) etkin v3 modelinin
ön işlemesini **bit bit** üretir (test: tests/unit/test_preprocessing.py). Bu yüzden önbellekteki
bankalar ve özellikler geçerli kalır.

**Veri artırma** yalnız bellek bankası için ve yalnız yönü anlam taşımayan ürünlerde kullanılır
(``configs/preprocessing/augmentation.json``); skorlanan test görüntüsüne hiçbir artırma uygulanmaz.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from adapt_vision.config import PROJECT_ROOT

CONFIG_DIR = PROJECT_ROOT / "configs" / "preprocessing"
IMAGENET_MEAN = (0.485, 0.456, 0.406)  # torchvision IMAGENET1K_V1 ile aynı
IMAGENET_STD = (0.229, 0.224, 0.225)


@dataclass(frozen=True)
class PreprocessConfig:
    input_size: int = 256
    pad_to_square: bool = False
    center_crop: float | None = None  # ör. 0,875; None = kapalı
    normalize: bool = True

    def is_default_v3(self) -> bool:
        return not self.pad_to_square and self.center_crop is None and self.normalize

    def suffix(self) -> str:
        """Varsayılan dışı adımlar önbellek anahtarına girer (varsayılan v3 için boş)."""
        if self.is_default_v3():
            return ""
        parts = []
        if self.pad_to_square:
            parts.append("pad")
        if self.center_crop is not None:
            parts.append(f"crop{self.center_crop:g}")
        if not self.normalize:
            parts.append("nonorm")
        return "-" + "-".join(parts)


def load_config(name: str = "patchcore_v3", input_size: int | None = None) -> PreprocessConfig:
    """``configs/preprocessing/<name>.json`` → yapılandırma. Her adım ``enabled`` ile açılır."""
    data = json.loads((CONFIG_DIR / f"{name}.json").read_text(encoding="utf-8"))
    steps = data["steps"]
    crop = steps["center_crop"]
    return PreprocessConfig(
        input_size=input_size or int(steps["resize"]["size"]),
        pad_to_square=bool(steps["pad_to_square"]["enabled"]),
        center_crop=float(crop["fraction"]) if crop["enabled"] else None,
        normalize=bool(steps["imagenet_normalize"]["enabled"]),
    )


def pad_to_square(image: Image.Image) -> tuple[Image.Image, tuple[int, int, int]]:
    """Siyah kenarla kareye tamamlar. Dönüş: (kare görüntü, (kenar, sol, üst))."""
    width, height = image.size
    side = max(width, height)
    left, top = (side - width) // 2, (side - height) // 2
    canvas = Image.new("RGB", (side, side), (0, 0, 0))
    canvas.paste(image, (left, top))
    return canvas, (side, left, top)


def resized_rgb(image: Image.Image, config: PreprocessConfig) -> Image.Image:
    """Normalizasyondan önceki hâl: RGB → (kenar doldurma) → (merkez kırpma) → yeniden boyut."""
    rgb = image.convert("RGB")
    if config.pad_to_square:
        rgb, _ = pad_to_square(rgb)
    size = config.input_size
    if config.center_crop is not None:
        big = int(round(size / config.center_crop))
        rgb = rgb.resize((big, big), Image.BILINEAR)
        offset = (big - size) // 2
        return rgb.crop((offset, offset, offset + size, offset + size))
    return rgb.resize((size, size), Image.BILINEAR)


def to_array(image: Image.Image, config: PreprocessConfig) -> np.ndarray:
    """Ağa giren dizi: [3, H, W] float32 (normalize edilmişse ImageNet ölçeğinde)."""
    x = np.asarray(resized_rgb(image, config), dtype=np.float32) / 255.0
    x = x.transpose(2, 0, 1)
    if config.normalize:
        mean = np.asarray(IMAGENET_MEAN, dtype=np.float32).reshape(3, 1, 1)
        std = np.asarray(IMAGENET_STD, dtype=np.float32).reshape(3, 1, 1)
        x = (x - mean) / std
    return np.ascontiguousarray(x, dtype=np.float32)


# ---- veri artırma (yalnız bellek bankası) -----------------------------------------------------
AUGMENTATIONS: dict[str, Callable[[Image.Image], Image.Image]] = {
    "hflip": lambda im: im.transpose(Image.FLIP_LEFT_RIGHT),
    "vflip": lambda im: im.transpose(Image.FLIP_TOP_BOTTOM),
    "rot90": lambda im: im.transpose(Image.ROTATE_90),
    "rot180": lambda im: im.transpose(Image.ROTATE_180),
    "rot270": lambda im: im.transpose(Image.ROTATE_270),
}


def augmentation_policy(path: Path | None = None) -> dict[str, list[str]]:
    """Ürün → bankaya eklenecek dönüşümler. Listede olmayan ürüne artırma uygulanmaz."""
    data = json.loads((path or CONFIG_DIR / "augmentation.json").read_text(encoding="utf-8"))
    policy = {c: list(v["transforms"]) for c, v in data["categories"].items() if v["transforms"]}
    unknown = {t for v in policy.values() for t in v} - AUGMENTATIONS.keys()
    if unknown:
        raise ValueError(f"Bilinmeyen artırma: {sorted(unknown)}")
    return policy


def describe(config: PreprocessConfig) -> dict:
    return {**asdict(config), "imagenet_mean": IMAGENET_MEAN, "imagenet_std": IMAGENET_STD}
