"""Nominal deney maliyeti (DEC-007 Karar 1, PB-46).

Sprint 3 pilotunda gerçek süreler paylaşılan önbellekten etkilendi: sonra çalışan kampanya,
öncekinin hesapladığı özellikleri bedavaya kullandı. Nominal maliyet bu sıra etkisini kaldırır:

    nominal(aday, koşul) = yeni_geçiş_sayısı × geçiş_başına_saniye
                           + ölçüm_sayısı × arama_saniyesi

- **Yeni geçiş:** adayın gerektirdiği (encoder sürümü, görüntü, çeşit) üçlülerinden, başlangıç
  yapılandırmasının (E0) aynı koşulda gerektirdiği kümede **olmayanlar**. E0 kümesi ortak
  önbellektir; bütün yöntemlere eşit ve ücretsizdir (needs §12.2).
- Sabitler soğuk önbellekle kalibre edilir (``calibrate``) ve protokolle birlikte dondurulur.
- Maliyet deneyden önce tam olarak bilinir; kampanyaların çalışma sırasından bağımsızdır.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Any

import numpy as np

from adapt_vision.experiments.evaluate import ModelConfig
from adapt_vision.vision.encoder import INPUT_SIZE, encoder_version

COST_MODEL_VERSION = "nominal-cost-v1"
AUGMENT_VARIANTS = {"brightness": ("b070", "b130")}
PASS_CONFIGS = [(224, None), (320, None), (224, "illum_norm"), (320, "illum_norm")]
SEARCH_CONFIGS = [(5000, 1), (5000, 3), (10000, 1), (10000, 3)]

FeatureKey = tuple[str, str, str | None]


def feature_keys(config: ModelConfig, condition_variant: str | None, bank: list[str],
                 reference: list[str], dev: list[str]) -> set[FeatureKey]:
    """Bir yapılandırmayı bir koşulda (ve temiz koşulda) ölçmek için gereken özellikler."""
    version = encoder_version(config.feature_layer, config.input_size, config.data_transform)
    keys: set[FeatureKey] = set()
    for path in bank:
        keys.add((version, path, None))
        for tag in AUGMENT_VARIANTS.get(config.bank_augment or "", ()):
            keys.add((version, path, tag))
    keys.update((version, path, None) for path in reference)
    for path in dev:
        keys.add((version, path, None))  # temiz koşul koruması her adayda ölçülür
        if condition_variant:
            keys.add((version, path, condition_variant))
    return keys


@dataclass(frozen=True)
class CostModel:
    seconds_per_pass: dict[str, float]   # "224|", "320|illum_norm" …
    search_seconds: dict[str, float]     # "5000|1" … (224 girdide tek ölçüm)

    @classmethod
    def load(cls, path: Path) -> CostModel:
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(data["seconds_per_pass"], data["search_seconds"])

    def per_pass(self, config: ModelConfig) -> float:
        return self.seconds_per_pass[f"{config.input_size}|{config.data_transform or ''}"]

    def search(self, config: ModelConfig) -> float:
        scale = (config.input_size / INPUT_SIZE) ** 2  # daha büyük girdi = daha çok bölge
        return self.search_seconds[f"{config.max_patches}|{config.k}"] * scale

    def nominal(self, candidate: ModelConfig, baseline: ModelConfig,
                condition_variant: str | None, bank: list[str], reference: list[str],
                dev: list[str]) -> dict[str, Any]:
        new = (feature_keys(candidate, condition_variant, bank, reference, dev)
               - feature_keys(baseline, condition_variant, bank, reference, dev))
        measurements = 2 if condition_variant else 1  # hedef koşul + temiz koşul
        seconds = len(new) * self.per_pass(candidate) + measurements * self.search(candidate)
        return {"model": COST_MODEL_VERSION, "new_passes": len(new),
                "measurements": measurements, "nominal_seconds": round(seconds, 3)}


def calibrate(image_paths: list[Path], passes: int = 30, warmup: int = 3,
              feature_dim: int = 48, query_patches: int = 54 * 196) -> dict[str, Any]:
    """Soğuk ölçüm: önbellek kullanılmaz; her yapılandırma için ortanca süre."""
    from PIL import Image
    from sklearn.neighbors import NearestNeighbors

    from adapt_vision.vision.encoder import Encoder

    chosen = image_paths[: passes + warmup]
    for path in chosen:  # disk okuma gürültüsü ilk yapılandırmaya yazılmasın
        path.read_bytes()
    per_pass = {}
    for size, transform in PASS_CONFIGS:
        encoder = Encoder(input_size=size, transform=transform)
        times = []
        for index, path in enumerate(chosen):
            start = time.perf_counter()
            with Image.open(path) as image:  # bir geçiş = dosyayı oku + çöz + dönüştür + ağ
                encoder.extract(image.convert("RGB"))
            if index >= warmup:
                times.append(time.perf_counter() - start)
        per_pass[f"{size}|{transform or ''}"] = round(median(times), 4)
    rng = np.random.default_rng(0)
    queries = rng.standard_normal((query_patches, feature_dim), dtype=np.float32)
    search = {}
    for patches, k in SEARCH_CONFIGS:
        bank = rng.standard_normal((patches, feature_dim), dtype=np.float32)
        times = []
        for _ in range(3):
            start = time.perf_counter()
            NearestNeighbors(n_neighbors=k).fit(bank).kneighbors(queries)
            times.append(time.perf_counter() - start)
        search[f"{patches}|{k}"] = round(median(times), 4)
    return {"cost_model": COST_MODEL_VERSION, "images": len(chosen) - warmup,
            "seconds_per_pass": per_pass, "search_seconds": search,
            "pass_includes": "dosya okuma + PNG çözme + (varsa) dönüşüm + encoder ileri geçişi",
            "note": "Katman 7 için katman 9'un süresi kullanılır (üst tahmin). Arama süresi "
                    "224 girdide tek ölçüm içindir; girdi büyüdükçe (boyut/224)² ile ölçeklenir."}
