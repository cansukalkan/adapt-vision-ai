"""Anomalib PatchCore adapter'ı (ADR-001, needs §7.1 [S4]).

Ön işleme kendi `resize_pad` dönüşümümüzdür (kırpma yok); ısı haritası orijinal
koordinatlara geri eşlenir. Memory bank kurulumu fit maliyetine dahildir (needs §7.1).
Anomalib backbone'u her forward'da `eval()` moduna alır; BatchNorm istatistikleri değişmez.
"""

from __future__ import annotations

import random
import time
from collections.abc import Iterator, Sequence
from pathlib import Path

import numpy as np
import torch
from anomalib.models.image.patchcore.torch_model import PatchcoreModel
from PIL import Image

from adapt_vision.data.transforms import PadInfo, ResizePadSpec, map_to_original, resize_pad
from adapt_vision.domain.base import DomainModel
from adapt_vision.storage.hashing import sha256_file
from adapt_vision.vision.base import FitReport, ModelOutput

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


class PatchCoreConfig(DomainModel):
    backbone: str = "wide_resnet50_2"
    layers: tuple[str, ...] = ("layer2", "layer3")
    pre_trained: bool = True
    image_size: int = 256
    coreset_ratio: float = 0.1
    num_neighbors: int = 9
    batch_size: int = 8
    device: str = "auto"


def _seed_everything(seed: int) -> None:
    """Anomalib KCenterGreedy, SparseRandomProjection(random_state=None) ile NumPy'nin global
    RNG'sini kullanır; yalnız torch seed'i coreset seçimini tekrarlanabilir yapmaz (NFR-01)."""
    random.seed(seed)
    np.random.seed(seed)  # noqa: NPY002 — üçüncü taraf kod global RNG'ye bağlı
    torch.manual_seed(seed)


def _resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


class PatchCoreAdapter:
    family = "patchcore"

    def __init__(self, config: PatchCoreConfig, *, seed: int) -> None:
        self.config = config
        self.seed = seed
        self.device = _resolve_device(config.device)
        torch.manual_seed(seed)
        self._model = PatchcoreModel(
            layers=list(config.layers), backbone=config.backbone,
            pre_trained=config.pre_trained, num_neighbors=config.num_neighbors,
        ).to(self.device)
        self._fitted = False
        self._mean = torch.tensor(IMAGENET_MEAN, device=self.device).view(1, 3, 1, 1)
        self._std = torch.tensor(IMAGENET_STD, device=self.device).view(1, 3, 1, 1)

    def _batches(self, images: Sequence[np.ndarray]) -> Iterator[tuple[torch.Tensor, list]]:
        spec = ResizePadSpec(target=self.config.image_size)
        for start in range(0, len(images), self.config.batch_size):
            tensors, infos = [], []
            for arr in images[start: start + self.config.batch_size]:
                padded, info = resize_pad(Image.fromarray(arr).convert("RGB"), spec, is_mask=False)
                tensors.append(torch.from_numpy(np.asarray(padded, dtype=np.float32) / 255.0))
                infos.append(info)
            x = torch.stack(tensors).permute(0, 3, 1, 2).to(self.device)
            yield (x - self._mean) / self._std, infos

    def fit(self, images: Sequence[np.ndarray]) -> FitReport:
        if not images:
            raise ValueError("fit için en az bir normal görüntü gerekli")
        start = time.perf_counter()
        _seed_everything(self.seed)
        self._model.train()
        with torch.no_grad():
            for x, _ in self._batches(images):
                self._model(x)
            self._model.subsample_embedding(sampling_ratio=self.config.coreset_ratio)
        self._model.eval()
        self._fitted = True
        if self.device.type == "cuda":
            torch.cuda.synchronize()
        return FitReport(len(images), int(self._model.memory_bank.shape[0]),
                         time.perf_counter() - start)

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]:
        if not self._fitted:
            raise RuntimeError("predict öncesi fit (veya load) gerekli")
        outputs: list[ModelOutput] = []
        with torch.no_grad():
            for x, infos in self._batches(images):
                batch = self._model(x)
                scores = batch.pred_score.detach().float().cpu().numpy().reshape(-1)
                maps = batch.anomaly_map.detach().float().cpu().numpy()[:, 0]
                outputs += [ModelOutput(float(s), self._to_original(m, info))
                            for s, m, info in zip(scores, maps, infos, strict=True)]
        return outputs

    @staticmethod
    def _to_original(amap: np.ndarray, info: PadInfo) -> np.ndarray:
        return map_to_original(amap, info, nearest=False).astype(np.float32)

    def save(self, path: Path) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"config": self.config.model_dump(mode="json"),
                    "state_dict": self._model.state_dict()}, path)
        return sha256_file(path)

    @classmethod
    def load(cls, path: Path, *, seed: int) -> PatchCoreAdapter:
        """Ağırlıklar state_dict'ten gelir (ağ indirmesi yok); kaydedilen config korunur."""
        payload = torch.load(path, map_location="cpu", weights_only=True)
        config = PatchCoreConfig.model_validate(payload["config"])
        adapter = cls(config.model_copy(update={"pre_trained": False}), seed=seed)
        adapter.config = config
        adapter._model.load_state_dict(payload["state_dict"])
        adapter._model.to(adapter.device).eval()
        adapter._fitted = True
        return adapter
