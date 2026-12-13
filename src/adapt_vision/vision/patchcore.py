"""PatchCore tarzı muayene modeli (v3 adayları, DEC-010 §2).

Roth vd., "Towards Total Recall in Industrial Anomaly Detection" (CVPR 2022) yönteminin
sade bir uygulaması:

1. Dondurulmuş WideResNet-50-2 (ImageNet) ``layer2`` ve ``layer3`` haritaları alınır.
2. Her harita 3×3 yerel ortalamadan geçer (komşuluk bilgisi), ``layer3`` ``layer2`` ızgarasına
   büyütülür, ikisi birleştirilir ve kanal ortalamasıyla ``embed_dim`` boyuta indirilir.
3. Eğitim (sağlam) patch'lerinden greedy k-center çekirdek kümesi seçilir (128 boyutlu
   rastgele izdüşümde), böylece banka küçük ama kapsayıcı olur.
4. Görüntü skoru = en uzak patch'in bankadaki en yakın komşusuna mesafesi.

Mevcut v1 (MobileNetV3, ``vision/bank.py``) değişmez; bu modül ayrı önbellek kullanır.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import tempfile
from collections.abc import Callable
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from adapt_vision.files import sha256_file
from adapt_vision.vision.preprocessing import AUGMENTATIONS, PreprocessConfig, to_array

WEIGHTS_SHA256_PREFIX = "95faca4d"  # torchvision wide_resnet50_2 IMAGENET1K_V1
PATCHCORE_VERSION = "patchcore-v1"


@dataclass(frozen=True)
class PatchCoreConfig:
    input_size: int = 224
    embed_dim: int = 512
    coreset_ratio: float = 0.10
    coreset_max: int = 20_000
    projection_dim: int = 128
    reference_fraction: float = 0.10
    seed: int = 20261117
    # DEC-016: omurga seçimi. Varsayılan (wrn50) anahtara ve sürüm adına girmez; v3 bankaları
    # ve önbellekteki özellikler aynen geçerli kalır.
    backbone: str = "wrn50"

    @property
    def encoder_version(self) -> str:
        if self.backbone == "wrn50":
            return f"wrn50_2-IMAGENET1K_V1-l2l3-avg3-d{self.embed_dim}-{self.input_size}-v1"
        return f"{BACKBONES[self.backbone]['tag']}-avg3-d{self.embed_dim}-{self.input_size}-v1"

    def key(self) -> str:
        fields = asdict(self)
        if fields["backbone"] == "wrn50":
            fields.pop("backbone")
        return hashlib.sha256(json.dumps({"v": PATCHCORE_VERSION, **fields},
                                         sort_keys=True).encode()).hexdigest()[:16]


CANDIDATES = {
    "pc224": PatchCoreConfig(input_size=224),
    "pc256": PatchCoreConfig(input_size=256),
    "pc320": PatchCoreConfig(input_size=320),
    # Öncelik 3 boyut ablasyonu (yalnız geliştirme verisi; etkin model değildir):
    "pc448": PatchCoreConfig(input_size=448),
}


# DEC-016 omurgaları (torchvision ImageNet ağırlıkları). ResNet türleri layer2 + layer3,
# DenseNet denseblock2 + denseblock3 (aynı adımlar: 1/8 ve 1/16).
BACKBONES = {
    "wrn50": {"fn": "wide_resnet50_2", "weights": "Wide_ResNet50_2_Weights.IMAGENET1K_V1",
              "tag": "wrn50_2-IMAGENET1K_V1-l2l3"},
    "wrn101": {"fn": "wide_resnet101_2", "weights": "Wide_ResNet101_2_Weights.IMAGENET1K_V1",
               "tag": "wrn101_2-IMAGENET1K_V1-l2l3"},
    "resnext101": {"fn": "resnext101_32x8d", "weights": "ResNeXt101_32X8D_Weights.IMAGENET1K_V1",
                   "tag": "resnext101_32x8d-IMAGENET1K_V1-l2l3"},
    "densenet201": {"fn": "densenet201", "weights": "DenseNet201_Weights.IMAGENET1K_V1",
                    "tag": "densenet201-IMAGENET1K_V1-db2db3"},
}


@lru_cache(maxsize=4)
def _backbone(name: str = "wrn50"):
    import torch
    import torchvision.models as tvm

    spec = BACKBONES[name]
    enum_name, member = spec["weights"].split(".")
    weights = getattr(getattr(tvm, enum_name), member)
    model = getattr(tvm, spec["fn"])(weights=weights).eval()
    transforms = weights.transforms()
    mean = torch.tensor(transforms.mean).view(1, 3, 1, 1)
    std = torch.tensor(transforms.std).view(1, 3, 1, 1)
    return model, mean, std


class PatchCoreEncoder:
    def __init__(self, config: PatchCoreConfig, threads: int = 8,
                 preprocess: PreprocessConfig | None = None):
        import torch

        torch.set_num_threads(threads)
        self.torch = torch
        self.config = config
        # Ön işleme tek modülde (vision/preprocessing.py). Varsayılan = etkin v3 ön işlemesi.
        self.preprocess = preprocess or PreprocessConfig(input_size=config.input_size)
        if self.preprocess.input_size != config.input_size:
            raise ValueError("Ön işleme boyutu ile model girdi boyutu aynı olmalı.")
        self.model, self.mean, self.std = _backbone(config.backbone)
        self.calls = 0

    @property
    def version(self) -> str:
        # Varsayılan ön işlemede sonek boştur: önbellekteki özellikler ve bankalar geçerli kalır.
        return self.config.encoder_version + self.preprocess.suffix()

    def extract(self, image: Image.Image) -> np.ndarray:
        """Dönüş: [H*W, embed_dim] float32 patch özellikleri (H = W = girdi / 8)."""
        torch = self.torch
        F = torch.nn.functional
        x = torch.from_numpy(to_array(image, self.preprocess))[None]
        m = self.model
        with torch.inference_mode():
            if self.config.backbone == "densenet201":
                f = m.features
                x = f.pool0(f.relu0(f.norm0(f.conv0(x))))
                l2 = f.denseblock2(f.transition1(f.denseblock1(x)))
                l3 = f.denseblock3(f.transition2(l2))
            else:
                x = m.maxpool(m.relu(m.bn1(m.conv1(x))))
                l2 = m.layer2(m.layer1(x))
                l3 = m.layer3(l2)
            l2 = F.avg_pool2d(l2, 3, stride=1, padding=1)
            l3 = F.avg_pool2d(l3, 3, stride=1, padding=1)
            l3 = F.interpolate(l3, size=l2.shape[-2:], mode="bilinear", align_corners=False)
            feats = torch.cat([l2, l3], dim=1)[0]                # [C, H, W]
            c, h, w = feats.shape
            flat = feats.permute(1, 2, 0).reshape(h * w, 1, c)  # [HW, 1, C]
            flat = F.adaptive_avg_pool1d(flat, self.config.embed_dim)[:, 0, :]
        self.calls += 1
        return flat.numpy().astype(np.float32)


def _atomic_save(path: Path, **arrays) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=path.suffix)
    os.close(fd)
    try:
        if path.suffix == ".npy":
            with open(tmp, "wb") as handle:
                np.save(handle, next(iter(arrays.values())))
        else:
            np.savez(tmp, **arrays)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def features_for(encoder: PatchCoreEncoder, path: Path, cache_dir: Path,
                 variant: tuple[str, Callable[[Image.Image], Image.Image]] | None = None,
                 ) -> np.ndarray:
    """Özellikler (float16 önbellek). ``variant``: (etiket, dönüşüm), ör. ışık normalizasyonu."""
    digest = sha256_file(path)
    name = f"{digest}_{variant[0]}.npy" if variant else f"{digest}.npy"
    target = cache_dir / "features" / encoder.version / name
    if target.is_file():
        try:
            return np.load(target).astype(np.float32)
        except (OSError, ValueError):
            target.unlink(missing_ok=True)
    with Image.open(path) as image:
        feats = encoder.extract(variant[1](image) if variant else image)
    _atomic_save(target, data=feats.astype(np.float16))
    return feats.astype(np.float16).astype(np.float32)  # önbellekten okunanla birebir aynı


def greedy_coreset(features: np.ndarray, size: int, projection_dim: int, seed: int) -> np.ndarray:
    """Greedy k-center: her adımda mevcut merkezlere en uzak patch eklenir. Dönüş: indeksler."""
    import torch

    n = len(features)
    if size >= n:
        return np.arange(n)
    generator = torch.Generator().manual_seed(seed)
    x = torch.from_numpy(features)
    scale = projection_dim ** 0.5
    projection = torch.randn(x.shape[1], projection_dim, generator=generator) / scale
    z = (x @ projection).contiguous()
    z_sq = (z * z).sum(dim=1)
    start = int(torch.randint(n, (1,), generator=generator))
    chosen = [start]

    def sq_dist_to(i: int) -> torch.Tensor:
        # |z - c|² = |z|² - 2 z·c + |c|²  (matris-vektör çarpımı; cdist'ten çok daha hızlı)
        return (z_sq - 2 * (z @ z[i]) + z_sq[i]).clamp_min_(0)

    min_dist = sq_dist_to(start)
    for _ in range(size - 1):
        nxt = int(torch.argmax(min_dist))
        chosen.append(nxt)
        torch.minimum(min_dist, sq_dist_to(nxt), out=min_dist)
    return np.sort(np.array(chosen))


class PatchCoreModel:
    def __init__(self, memory: np.ndarray, reference_scores: list[float], meta: dict):
        import torch

        self.torch = torch
        self.memory = torch.from_numpy(memory.astype(np.float32))
        self.reference_scores = reference_scores
        self.meta = meta

    def patch_distances(self, features: np.ndarray, k: int = 1) -> np.ndarray:
        """Patch başına bankadaki en yakın ``k`` komşuya ortalama uzaklık (k = 1: v3)."""
        torch = self.torch
        query = torch.from_numpy(features.astype(np.float32))
        if k == 1:
            best = torch.full((len(query),), float("inf"))
            for start in range(0, len(self.memory), 8192):
                chunk = self.memory[start:start + 8192]
                best = torch.minimum(best, torch.cdist(query, chunk).min(dim=1).values)
            return best.numpy()
        kept = None
        for start in range(0, len(self.memory), 8192):
            chunk = torch.cdist(query, self.memory[start:start + 8192])
            merged = chunk if kept is None else torch.cat([kept, chunk], dim=1)
            kept = merged.topk(min(k, merged.shape[1]), dim=1, largest=False).values
        return kept.mean(dim=1).numpy()

    def score(self, features: np.ndarray, k: int = 1) -> tuple[float, np.ndarray]:
        distances = self.patch_distances(features, k)
        side = int(round(len(distances) ** 0.5))
        return float(distances.max()), distances.reshape(side, side).astype(np.float32)


def split_train(paths: list[Path], config: PatchCoreConfig) -> tuple[list[Path], list[Path]]:
    ordered = sorted(paths, key=lambda p: p.as_posix())
    random.Random(config.seed).shuffle(ordered)
    n_ref = max(1, round(len(ordered) * config.reference_fraction))
    return ordered[n_ref:], ordered[:n_ref]


def fit(name: str, train_paths: list[Path], encoder: PatchCoreEncoder, cache_dir: Path,
        progress=None, augment: tuple[str, ...] = (),
        extra_bank: tuple[Path, ...] = ()) -> PatchCoreModel:
    """``augment``: yalnız bellek bankasına eklenecek dönüşümler (ör. ("hflip", "rot90")).

    ``extra_bank``: insanın "aslında sağlam" diye onayladığı ek görüntüler (DEC-018 §2). Yalnız
    bankaya eklenir; train'in banka / referans ayrımı değişmez. Boşsa anahtar eskisiyle aynıdır.

    Referans (eşik) görüntüleri ve skorlanan görüntüler artırılmaz. Artırma ya da varsayılan dışı
    ön işleme banka anahtarına girer; varsayılanda anahtar eskisiyle aynıdır.
    """
    config = encoder.config
    bank_paths, ref_paths = split_train(train_paths, config)
    extras = sorted({p.as_posix() for p in extra_bank} - {p.as_posix() for p in bank_paths})
    bank_paths = bank_paths + [Path(p) for p in extras]
    fields = {"config": config.key(), "bank": [p.as_posix() for p in bank_paths],
              "reference": [p.as_posix() for p in ref_paths]}
    if augment:
        fields["augment"] = list(augment)
    if extras:
        fields["extra_bank"] = extras
    # Ön işleme bilgisi olmayan kodlayıcılar (ör. testteki sahte kodlayıcı) da çalışır.
    preprocess = getattr(encoder, "preprocess", None)
    if preprocess is not None and preprocess.suffix():
        fields["preprocess"] = preprocess.suffix()
    payload = json.dumps(fields, sort_keys=True)
    key = hashlib.sha256(payload.encode()).hexdigest()[:16]
    bank_file = cache_dir / "patchcore" / f"{name}_{key}.npz"
    if bank_file.is_file():
        with np.load(bank_file, allow_pickle=False) as data:
            return PatchCoreModel(data["memory"].astype(np.float32),
                                  [float(v) for v in data["reference_scores"]],
                                  json.loads(str(data["meta"])))
    stacked = []
    variants = [(f"aug-{t}", AUGMENTATIONS[t]) for t in augment]
    for i, path in enumerate(bank_paths):
        stacked.append(features_for(encoder, path, cache_dir))
        for variant in variants:
            stacked.append(features_for(encoder, path, cache_dir, variant))
        if progress and (i + 1) % 25 == 0:
            progress(i + 1, len(bank_paths))
    all_patches = np.concatenate(stacked)
    size = min(config.coreset_max, max(1, int(len(all_patches) * config.coreset_ratio)))
    index = greedy_coreset(all_patches, size, config.projection_dim, config.seed)
    # Diskteki (float16) bellekle birebir aynı olsun diye skorlamadan ÖNCE yuvarlanır:
    # ilk kurulum ile önbellekten yükleme aynı skorları verir (yeniden üretim).
    memory = all_patches[index].astype(np.float16).astype(np.float32)
    model = PatchCoreModel(memory, [], {})
    reference_scores = [model.score(features_for(encoder, p, cache_dir))[0] for p in ref_paths]
    meta = {"version": PATCHCORE_VERSION, "encoder": encoder.version, "key": key, "name": name,
            "config": asdict(config), "n_bank_images": len(bank_paths),
            "n_reference_images": len(ref_paths), "patches_total": int(len(all_patches)),
            "memory_patches": int(len(memory)), "augment": list(augment),
            "n_extra_bank_images": len(extras)}
    _atomic_save(bank_file, memory=memory.astype(np.float16),
                 reference_scores=np.array(reference_scores), meta=np.array(json.dumps(meta)))
    return PatchCoreModel(memory, reference_scores, meta)
