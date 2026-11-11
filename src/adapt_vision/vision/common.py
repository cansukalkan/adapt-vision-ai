"""Görsel adapter'ların ortak yardımcıları: tohumlama, cihaz seçimi, tensör hazırlığı.

Ön işleme kendi `resize_pad` dönüşümümüzdür (en-boy oranı korunur, kırpma yok; needs §7.2).
"""

from __future__ import annotations

import random
from collections.abc import Iterator, Sequence

import numpy as np
import torch
from PIL import Image

from adapt_vision.data.transforms import PadInfo, ResizePadSpec, resize_pad

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def seed_everything(seed: int) -> None:
    """Anomalib KCenterGreedy, SparseRandomProjection(random_state=None) ile NumPy'nin global
    RNG'sini kullanır; yalnız torch seed'i coreset seçimini tekrarlanabilir yapmaz (NFR-01)."""
    random.seed(seed)
    np.random.seed(seed)  # noqa: NPY002 — üçüncü taraf kod global RNG'ye bağlı
    torch.manual_seed(seed)


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


def padded_batches(
    images: Sequence[np.ndarray],
    *,
    image_size: int,
    batch_size: int,
    device: torch.device,
    normalize: bool,
) -> Iterator[tuple[torch.Tensor, list[PadInfo]]]:
    spec = ResizePadSpec(target=image_size)
    mean = torch.tensor(IMAGENET_MEAN, device=device).view(1, 3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=device).view(1, 3, 1, 1)
    for start in range(0, len(images), batch_size):
        tensors, infos = [], []
        for arr in images[start: start + batch_size]:
            padded, info = resize_pad(Image.fromarray(arr).convert("RGB"), spec, is_mask=False)
            tensors.append(torch.from_numpy(np.asarray(padded, dtype=np.float32) / 255.0))
            infos.append(info)
        x = torch.stack(tensors).permute(0, 3, 1, 2).to(device)
        yield ((x - mean) / std if normalize else x), infos
