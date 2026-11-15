"""Dondurulmuş MobileNetV3-Small özellik çıkarıcısı.

Görüntü en-boy oranı korunarak kareye tamamlanır (letterbox), sonra 224×224'e küçültülür
(needs §7.2). ``features[:9]`` katmanının 14×14×48 haritasındaki her nokta bir "patch"
özelliğidir. Isı haritasını orijinal koordinatlara geri taşımak için letterbox bilgisi de döner.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image

INPUT_SIZE = 224
FEATURE_LAYER = 9
def encoder_version(feature_layer: int = FEATURE_LAYER, input_size: int = INPUT_SIZE,
                    transform: str | None = None) -> str:
    base = f"mobilenet_v3_small-IMAGENET1K_V1-features{feature_layer}-{input_size}-letterbox-v1"
    return f"{base}+{transform}" if transform else base


ENCODER_VERSION = encoder_version()


@lru_cache(maxsize=1)
def _weights_model():
    """Ağırlıklar süreç başına bir kez yüklenir; farklı katman yapılandırmaları paylaşır."""
    from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

    weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
    return mobilenet_v3_small(weights=weights).eval(), weights.transforms()


@dataclass(frozen=True)
class Letterbox:
    """Kare tuvale yerleştirilen görüntünün konumu (tuval pikseli cinsinden)."""

    side: int
    left: int
    top: int
    width: int
    height: int


def letterbox(image: Image.Image) -> tuple[Image.Image, Letterbox]:
    rgb = image.convert("RGB")
    width, height = rgb.size
    side = max(width, height)
    left, top = (side - width) // 2, (side - height) // 2
    canvas = Image.new("RGB", (side, side), (0, 0, 0))
    canvas.paste(rgb, (left, top))
    return canvas, Letterbox(side, left, top, width, height)


class Encoder:
    """Ağ bir kez yüklenir; ``extract`` her çağrıda tek görüntü işler (batch = 1)."""

    def __init__(self, threads: int = 4, feature_layer: int = FEATURE_LAYER,
                 input_size: int = INPUT_SIZE, transform: str | None = None):
        import torch

        torch.set_num_threads(threads)
        model, transforms = _weights_model()
        self._torch = torch
        self._net = model.features[:feature_layer]
        self._mean = torch.tensor(transforms.mean).view(3, 1, 1)
        self._std = torch.tensor(transforms.std).view(3, 1, 1)
        self.input_size = input_size
        self._transform = None
        if transform:
            from adapt_vision.experiments.conditions import DATA_TRANSFORMS

            self._transform = DATA_TRANSFORMS[transform]
        self.version = encoder_version(feature_layer, input_size, transform)
        self.calls = 0

    def extract(self, image: Image.Image) -> tuple[np.ndarray, Letterbox]:
        """Dönüş: (patch özellikleri [H*W, C] float32, letterbox bilgisi)."""
        if self._transform is not None:
            image = self._transform(image)
        square, box = letterbox(image)
        resized = square.resize((self.input_size, self.input_size), Image.BILINEAR)
        array = np.asarray(resized, dtype=np.float32) / 255.0
        tensor = self._torch.from_numpy(array).permute(2, 0, 1)
        tensor = ((tensor - self._mean) / self._std).unsqueeze(0)
        with self._torch.inference_mode():
            fmap = self._net(tensor)[0]
        self.calls += 1
        return fmap.flatten(1).T.contiguous().numpy().astype(np.float32), box

    @staticmethod
    def grid_size() -> int:
        return INPUT_SIZE // 16
