"""Anomalib EfficientAD adapter'ı (ADR-001, ADR-010, needs §7.1 [S5]).

Eğitim döngüsü Anomalib'in Lightning modülü olmadan, `EfficientAdModel` üzerinde yazılır.
Lightning sürümü harita quantile'larını doğrulama verisinde hesaplar; bu projede o veri
değerlendirme kümesidir. Bu adapter quantile'ları train'den ayrılan normal görüntülerde
(`quantile_holdout`) hesaplar, böylece değerlendirme verisi fit'e girmez (needs §5.3).
ImageNet ceza terimi orijinal yöntemin parçasıdır; ceza görüntüleri (Imagenette) dışarıdan
verilir. Teacher ağırlıkları önceden eğitilmiştir ve dondurulur.
"""

from __future__ import annotations

import time
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Literal

import numpy as np
import torch
from anomalib.models.image.efficient_ad.torch_model import EfficientAdModel, EfficientAdModelSize
from PIL import Image
from pydantic import Field

from adapt_vision.data.transforms import PadInfo, map_to_original
from adapt_vision.domain.base import DomainModel
from adapt_vision.storage.hashing import sha256_file
from adapt_vision.vision.base import FitReport, ModelOutput
from adapt_vision.vision.common import padded_batches, resolve_device, seed_everything

TEACHER_OUT_CHANNELS = 384
MIN_IMAGE_SIZE = 256  # autoencoder'ın kabul ettiği en küçük giriş (Sprint 3 API spike'ı)
GRAYSCALE_P = 0.3  # Anomalib ceza dönüşümündeki RandomGrayscale olasılığı


class EfficientAdConfig(DomainModel):
    model_size: Literal["small", "medium"] = "small"
    image_size: int = Field(default=256, ge=MIN_IMAGE_SIZE)
    train_steps: int = Field(default=10_000, ge=1)  # makale 70 000; DEC-003 pilotla sabitler
    lr: float = Field(default=1e-4, gt=0)
    weight_decay: float = Field(default=1e-5, ge=0)
    quantile_holdout: float = Field(default=0.1, gt=0, lt=1)
    batch_size: int = Field(default=8, ge=1)  # tahmin/istatistik batch'i; eğitim batch'i 1
    device: str = "auto"


def penalty_tensor(path: Path, image_size: int, rng: np.random.Generator) -> torch.Tensor:
    """Anomalib ceza dönüşümü: 2× boyuta resize, p=0,3 gri ton, merkez kırpma, [0, 1]."""
    with Image.open(path) as img:
        big = img.convert("RGB").resize((2 * image_size, 2 * image_size),
                                        Image.Resampling.BILINEAR)
    if rng.random() < GRAYSCALE_P:
        big = big.convert("L").convert("RGB")
    off = image_size // 2
    crop = big.crop((off, off, off + image_size, off + image_size))
    arr = np.asarray(crop, dtype=np.float32) / 255.0
    return torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0)


class EfficientAdAdapter:
    family = "efficientad"
    localizes = True

    def __init__(
        self,
        config: EfficientAdConfig,
        *,
        seed: int,
        teacher_weights: Path | None = None,
        penalty_paths: Sequence[Path] = (),
    ) -> None:
        self.config, self.seed = config, seed
        self.device = resolve_device(config.device)
        self.penalty_paths = tuple(penalty_paths)
        self.teacher_weights_sha256: str | None = None
        torch.manual_seed(seed)
        size = EfficientAdModelSize.S if config.model_size == "small" else EfficientAdModelSize.M
        self._model = EfficientAdModel(teacher_out_channels=TEACHER_OUT_CHANNELS, model_size=size)
        if teacher_weights is not None:
            state = torch.load(teacher_weights, map_location="cpu", weights_only=True)
            self._model.teacher.load_state_dict(state)
            self.teacher_weights_sha256 = sha256_file(teacher_weights)
        self._model.teacher.eval().requires_grad_(False)
        self._model.to(self.device)
        self._fitted = False

    def _batches(
        self, images: Sequence[np.ndarray]
    ) -> Iterator[tuple[torch.Tensor, list[PadInfo]]]:
        return padded_batches(images, image_size=self.config.image_size,
                              batch_size=self.config.batch_size, device=self.device,
                              normalize=False)

    def _teacher_mean_std(self, train: torch.Tensor) -> dict[str, torch.Tensor]:
        total = total_sq = None
        count = 0
        with torch.no_grad():
            for start in range(0, len(train), self.config.batch_size):
                out = self._model.teacher(train[start: start + self.config.batch_size])
                s, sq = out.sum(dim=(0, 2, 3)), (out ** 2).sum(dim=(0, 2, 3))
                total = s if total is None else total + s
                total_sq = sq if total_sq is None else total_sq + sq
                count += out.shape[0] * out.shape[2] * out.shape[3]
        mean = total / count
        std = torch.sqrt(torch.clamp(total_sq / count - mean ** 2, min=1e-12))
        return {"mean": mean.view(1, -1, 1, 1), "std": std.view(1, -1, 1, 1)}

    def _map_quantiles(self, hold: Sequence[np.ndarray]) -> dict[str, torch.Tensor]:
        st, ae = [], []
        with torch.no_grad():
            for x, _ in self._batches(hold):
                map_st, map_ae = self._model.get_maps(x, normalize=False)
                st.append(map_st.flatten().cpu().numpy())
                ae.append(map_ae.flatten().cpu().numpy())
        st_all, ae_all = np.concatenate(st), np.concatenate(ae)
        values = {"qa_st": np.quantile(st_all, 0.9), "qb_st": np.quantile(st_all, 0.995),
                  "qa_ae": np.quantile(ae_all, 0.9), "qb_ae": np.quantile(ae_all, 0.995)}
        return {k: torch.tensor(float(v), device=self.device) for k, v in values.items()}

    @staticmethod
    def _freeze(params: torch.nn.ParameterDict) -> None:
        for p in params.values():
            p.requires_grad_(False)

    def fit(self, images: Sequence[np.ndarray]) -> FitReport:
        if len(images) < 2:
            raise ValueError("EfficientAD için en az iki normal görüntü gerekli (fit + quantile)")
        if not self.penalty_paths:
            raise ValueError("ImageNet ceza görüntüleri gerekli (penalty_paths)")
        start = time.perf_counter()
        seed_everything(self.seed)
        rng = np.random.default_rng(self.seed)
        order = rng.permutation(len(images))
        n_hold = max(1, round(len(images) * self.config.quantile_holdout))
        hold = [images[i] for i in order[:n_hold]]
        train = torch.cat([x for x, _ in self._batches([images[i] for i in order[n_hold:]])])
        model = self._model
        model.mean_std.update(self._teacher_mean_std(train))
        self._freeze(model.mean_std)

        steps = self.config.train_steps
        params = list(model.student.parameters()) + list(model.ae.parameters())
        optimizer = torch.optim.Adam(params, lr=self.config.lr,
                                     weight_decay=self.config.weight_decay)
        scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=max(1, int(0.95 * steps)),
                                                    gamma=0.1)
        model.train()
        model.teacher.eval()
        loss = torch.zeros(())
        for _ in range(steps):
            i = int(rng.integers(len(train)))
            path = self.penalty_paths[int(rng.integers(len(self.penalty_paths)))]
            penalty = penalty_tensor(path, self.config.image_size, rng).to(self.device)
            loss_st, loss_ae, loss_stae = model(batch=train[i: i + 1], batch_imagenet=penalty)
            loss = loss_st + loss_ae + loss_stae
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            scheduler.step()
        model.eval()
        model.quantiles.update(self._map_quantiles(hold))
        self._freeze(model.quantiles)
        self._fitted = True
        if self.device.type == "cuda":
            torch.cuda.synchronize()
        return FitReport(n_images=len(images), seconds=time.perf_counter() - start,
                         train_steps=steps, final_loss=float(loss.detach().cpu()))

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]:
        if not self._fitted:
            raise RuntimeError("predict öncesi fit (veya load) gerekli")
        self._model.eval()
        outputs: list[ModelOutput] = []
        with torch.no_grad():
            for x, infos in self._batches(images):
                batch = self._model(x)
                scores = batch.pred_score.detach().float().cpu().numpy().reshape(-1)
                maps = batch.anomaly_map.detach().float().cpu().numpy()[:, 0]
                outputs += [ModelOutput(float(s), map_to_original(m, info, nearest=False)
                                        .astype(np.float32))
                            for s, m, info in zip(scores, maps, infos, strict=True)]
        return outputs

    def save(self, path: Path) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"config": self.config.model_dump(mode="json"),
                    "state_dict": self._model.state_dict(),
                    "teacher_weights_sha256": self.teacher_weights_sha256}, path)
        return sha256_file(path)

    @classmethod
    def load(cls, path: Path, *, seed: int) -> EfficientAdAdapter:
        """Teacher dahil tüm ağırlıklar state_dict'ten gelir (ağ indirmesi yok)."""
        payload = torch.load(path, map_location="cpu", weights_only=True)
        adapter = cls(EfficientAdConfig.model_validate(payload["config"]), seed=seed)
        adapter._model.load_state_dict(payload["state_dict"])
        adapter._model.to(adapter.device).eval()
        adapter.teacher_weights_sha256 = payload["teacher_weights_sha256"]
        adapter._fitted = True
        return adapter
