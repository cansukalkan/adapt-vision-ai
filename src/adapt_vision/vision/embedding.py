"""Sabit encoder embedding'i (needs §6.2 drift). Eğitilmez; yalnız dağılım izlemesi içindir.

Ağırlık kimliği (`id`) her drift kaydına yazılır. Ön eğitimli ağırlıklar torchvision'dan gelir.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import torch
from torchvision.models import ResNet18_Weights, resnet18

from adapt_vision.vision.common import padded_batches, resolve_device

EMBEDDER_ID = "torchvision_resnet18_imagenet1k_v1"


class ImageEmbedder:
    def __init__(
        self,
        *,
        pre_trained: bool = True,
        image_size: int = 224,
        batch_size: int = 16,
        device: str = "auto",
    ) -> None:
        self.image_size, self.batch_size = image_size, batch_size
        self.device = resolve_device(device)
        net = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1 if pre_trained else None)
        net.fc = torch.nn.Identity()
        self.net = net.eval().to(self.device)
        self.id = EMBEDDER_ID if pre_trained else "resnet18_random"

    def embed(self, images: Sequence[np.ndarray]) -> np.ndarray:
        if len(images) == 0:
            raise ValueError("embedding için en az bir görüntü gerekli")
        out = []
        with torch.no_grad():
            for x, _ in padded_batches(images, image_size=self.image_size,
                                       batch_size=self.batch_size, device=self.device,
                                       normalize=True):
                out.append(self.net(x).float().cpu().numpy())
        return np.concatenate(out)
