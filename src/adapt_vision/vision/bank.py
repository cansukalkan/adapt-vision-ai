"""Normal patch bankası ve patch-NN skoru.

1. Kategorinin ``train`` görüntülerinden seed'li en fazla ``n_bank + n_reference`` görüntü seçilir.
2. ``n_reference`` görüntü bankaya **girmez**; bunların skorları "normal referans aralığı"dır.
3. Bankaya giren görüntülerin patch'leri birleştirilir ve en fazla ``max_patches`` tane tutulur.
4. Bir görüntünün skoru, en uzak patch'inin bankadaki en yakın normal patch'e mesafesidir.

Görüntü özellikleri ``cache/features/<encoder>/<sha256>.npy`` dosyasında, banka ise
``cache/banks/`` altında tutulur. Aynı girdilerle ikinci kurulum ağı yeniden çalıştırmaz.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance
from sklearn.neighbors import NearestNeighbors

from adapt_vision.files import sha256_file
from adapt_vision.vision.encoder import Encoder

BANK_VERSION = "patchnn-v1"
SHARD_SIZE = 10

ProgressCallback = Callable[[int, int], None]


@dataclass(frozen=True)
class BankConfig:
    n_bank: int = 90
    n_reference: int = 10
    max_patches: int = 5000
    seed: int = 20261116
    k: int = 1  # skor: en yakın k normal patch'in ortalama mesafesi (bankayı değiştirmez)
    augment: str | None = None  # "brightness": bankaya parlaklık kopyaları da eklenir

    def key_fields(self) -> dict:
        """Banka içeriğini etkileyen alanlar. Varsayılanlar eski anahtarla birebir aynıdır."""
        fields = {"n_bank": self.n_bank, "n_reference": self.n_reference,
                  "max_patches": self.max_patches, "seed": self.seed}
        if self.augment:
            fields["augment"] = self.augment
        return fields


DEFAULT_BANK_CONFIG = BankConfig()


def _save_npy_atomic(array: np.ndarray, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, suffix=".tmp")
    os.close(fd)
    try:
        with open(tmp, "wb") as handle:
            np.save(handle, array)
        os.replace(tmp, out)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


Variant = tuple[str, Callable[[Image.Image], Image.Image]]


def cached_features(encoder: Encoder, path: Path, cache_dir: Path,
                    variant: Variant | None = None) -> np.ndarray:
    """Görüntü özellikleri; anahtar = dosyanın SHA-256'sı (+ varsa çeşit/koşul etiketi)."""
    digest = sha256_file(path)
    name = f"{digest}_{variant[0]}.npy" if variant else f"{digest}.npy"
    target = cache_dir / "features" / encoder.version / name
    if target.is_file():
        try:
            return np.load(target)
        except (OSError, ValueError):
            target.unlink(missing_ok=True)  # bozuk önbellek kabul edilmez (NFR-16)
    with Image.open(path) as image:
        source = variant[1](image) if variant else image
        features, _ = encoder.extract(source)
    _save_npy_atomic(features, target)
    return features


class Bank:
    def __init__(self, patches: np.ndarray, reference_scores: list[float], meta: dict,
                 k: int = 1):
        self.patches = patches
        self.reference_scores = reference_scores
        self.meta = meta
        self.k = k
        self._nn = NearestNeighbors(n_neighbors=k).fit(patches)

    @property
    def normal_reference_max(self) -> float:
        return max(self.reference_scores)

    def score(self, features: np.ndarray) -> tuple[float, np.ndarray]:
        distances, _ = self._nn.kneighbors(features)
        flat = distances.mean(axis=1)  # k = 1 iken en yakın komşu mesafesi
        side = int(round(len(flat) ** 0.5))
        return float(flat.max()), flat.reshape(side, side).astype(np.float32)


def select_images(paths: list[Path], config: BankConfig) -> tuple[list[Path], list[Path]]:
    ordered = sorted(paths, key=lambda p: p.as_posix())
    random.Random(config.seed).shuffle(ordered)
    chosen = ordered[: config.n_bank + config.n_reference]
    return chosen[: config.n_bank], chosen[config.n_bank:]


def _bank_key(encoder_version: str, bank_paths: list[Path], ref_paths: list[Path],
              config: BankConfig) -> str:
    payload = json.dumps({
        "bank_version": BANK_VERSION, "encoder": encoder_version, "config": config.key_fields(),
        "bank": [p.as_posix() for p in bank_paths], "reference": [p.as_posix() for p in ref_paths],
    }, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def build_bank(
    name: str,
    train_paths: list[Path],
    encoder: Encoder,
    cache_dir: Path,
    config: BankConfig = DEFAULT_BANK_CONFIG,
    progress: ProgressCallback | None = None,
) -> Bank:
    if len(train_paths) < 2:
        raise ValueError("Banka için en az iki normal eğitim görüntüsü gerekir.")
    bank_paths, ref_paths = select_images(train_paths, config)
    if not ref_paths:  # çok az görüntü varsa bir tanesini referansa ayır
        bank_paths, ref_paths = bank_paths[:-1], bank_paths[-1:]
    key = _bank_key(encoder.version, bank_paths, ref_paths, config)
    bank_file = cache_dir / "banks" / f"{name}_{key}.npz"
    if bank_file.is_file():
        with np.load(bank_file, allow_pickle=False) as data:
            meta = json.loads(str(data["meta"]))
            if progress:
                progress(meta["n_bank_images"] + meta["n_reference_images"],
                         meta["n_bank_images"] + meta["n_reference_images"])
            return Bank(data["patches"], [float(v) for v in data["reference_scores"]], meta,
                        config.k)

    total = len(bank_paths) + len(ref_paths)
    done = 0
    patches = []
    for path in bank_paths:
        patches.append(cached_features(encoder, path, cache_dir))
        if config.augment == "brightness":
            for tag, factor in (("b070", 0.7), ("b130", 1.3)):
                def brighten(im: Image.Image, f: float = factor) -> Image.Image:
                    return ImageEnhance.Brightness(im.convert("RGB")).enhance(f)

                patches.append(cached_features(encoder, path, cache_dir, (tag, brighten)))
        done += 1
        if progress and (done % SHARD_SIZE == 0 or done == len(bank_paths)):
            progress(done, total)
    stacked = np.concatenate(patches)
    if len(stacked) > config.max_patches:
        keep = np.random.default_rng(config.seed).choice(len(stacked), config.max_patches,
                                                         replace=False)
        stacked = stacked[np.sort(keep)]
    provisional = Bank(stacked, [0.0], {}, config.k)
    reference_scores = []
    for path in ref_paths:
        reference_scores.append(provisional.score(cached_features(encoder, path, cache_dir))[0])
        done += 1
    if progress:
        progress(done, total)
    meta = {
        "bank_version": BANK_VERSION, "encoder": encoder.version, "key": key, "name": name,
        "n_bank_images": len(bank_paths), "n_reference_images": len(ref_paths),
        "patches": int(len(stacked)), "seed": config.seed, "k": config.k,
        "augment": config.augment,
    }
    bank_file.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=bank_file.parent, suffix=".npz")
    os.close(fd)
    try:
        np.savez(tmp, patches=stacked, reference_scores=np.array(reference_scores),
                 meta=np.array(json.dumps(meta)))
        os.replace(tmp, bank_file)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return Bank(stacked, reference_scores, meta, config.k)
