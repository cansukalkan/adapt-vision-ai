"""CPU kaynak pilotu (needs §22 "Kaynak kapısı", §27.2).

MobileNetV3-Small (ImageNet ön eğitimli, dondurulmuş) ile şunları ölçer:
  - görüntü okuma + ön işleme süresi,
  - özellik çıkarma (encoder) süresi,
  - sınırlı patch bankası + en yakın komşu (k=1) sorgu süresi,
  - tepe bellek (RSS).

Bu bir **hız ve bellek** ölçümüdür; anomali tespiti doğruluğu ölçülmez.
Yalnız resmi eğitim kümesindeki normal görüntüler kullanılır (test/final verisine dokunulmaz).

Çalıştırma:
    uv run --extra vision python scripts/cpu_pilot.py
"""

from __future__ import annotations

import json
import platform
import random
import statistics
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import psutil
import torch
import torchvision
from PIL import Image
from sklearn.neighbors import NearestNeighbors
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

from adapt_vision.config import get_settings
from adapt_vision.files import sha256_file, write_json_atomic

CATEGORY = "capsule"
SEED = 20261116
WARMUP = 5
MEASURED = 20
INPUT_SIZE = 224
THREADS = 4
FEATURE_LAYER = 9  # model.features[:9] → uzamsal özellik haritası
MAX_BANK_PATCHES = 5000


def _percentile(values: list[float], q: float) -> float:
    return float(np.percentile(np.array(values), q))


def _summary(values_s: list[float]) -> dict[str, float]:
    ms = [v * 1000 for v in values_s]
    return {
        "mean_ms": round(statistics.mean(ms), 2),
        "p50_ms": round(_percentile(ms, 50), 2),
        "p95_ms": round(_percentile(ms, 95), 2),
        "max_ms": round(max(ms), 2),
    }


def main() -> None:
    settings = get_settings()
    root = settings.project_root
    process = psutil.Process()
    peak_rss = process.memory_info().rss

    def sample_rss() -> None:
        nonlocal peak_rss
        peak_rss = max(peak_rss, process.memory_info().rss)

    torch.set_num_threads(THREADS)
    torch.manual_seed(SEED)

    images_dir = settings.raw_root / "mvtec_ad" / CATEGORY / "train" / "good"
    all_images = sorted(images_dir.glob("*.png"))
    chosen = random.Random(SEED).sample(all_images, WARMUP + MEASURED)

    weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
    t0 = time.perf_counter()
    model = mobilenet_v3_small(weights=weights).eval()
    load_s = time.perf_counter() - t0
    encoder = model.features[:FEATURE_LAYER]
    weights_file = Path(torch.hub.get_dir()) / "checkpoints" / Path(weights.url).name
    mean = torch.tensor(weights.transforms().mean).view(3, 1, 1)
    std = torch.tensor(weights.transforms().std).view(3, 1, 1)
    sample_rss()

    def preprocess(path: Path) -> torch.Tensor:
        with Image.open(path) as image:
            rgb = image.convert("RGB").resize((INPUT_SIZE, INPUT_SIZE), Image.BILINEAR)
        array = torch.from_numpy(np.asarray(rgb, dtype=np.float32) / 255.0).permute(2, 0, 1)
        return ((array - mean) / std).unsqueeze(0)

    read_times: list[float] = []
    encode_times: list[float] = []
    patches: list[np.ndarray] = []
    feature_shape: list[int] = []
    with torch.inference_mode():
        for index, path in enumerate(chosen):
            t_read = time.perf_counter()
            batch = preprocess(path)
            t_enc = time.perf_counter()
            fmap = encoder(batch)
            t_end = time.perf_counter()
            sample_rss()
            if index < WARMUP:
                continue
            read_times.append(t_enc - t_read)
            encode_times.append(t_end - t_enc)
            feature_shape = list(fmap.shape)
            # (1, C, H, W) → (H*W, C): her uzamsal konum bir "patch" özelliğidir.
            patches.append(fmap[0].flatten(1).T.contiguous().numpy())

    half = MEASURED // 2
    bank = np.concatenate(patches[:half])
    if len(bank) > MAX_BANK_PATCHES:
        keep = np.random.default_rng(SEED).choice(len(bank), MAX_BANK_PATCHES, replace=False)
        bank = bank[np.sort(keep)]
    t_fit = time.perf_counter()
    index = NearestNeighbors(n_neighbors=1).fit(bank)
    fit_s = time.perf_counter() - t_fit
    query_times = []
    for query in patches[half:]:
        t_q = time.perf_counter()
        distances, _ = index.kneighbors(query)
        float(distances.max())  # görüntü skoru = en uzak patch mesafesi (yalnız süre için)
        query_times.append(time.perf_counter() - t_q)
        sample_rss()

    per_image = [r + e + q for r, e, q in zip(read_times[half:], encode_times[half:], query_times,
                                               strict=True)]
    result = {
        "schema_version": "1.0",
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "purpose": "Kaynak pilotu: hız ve bellek. Doğruluk ölçümü değildir.",
        "hardware": {
            "processor": platform.processor(),
            "cpu_logical": psutil.cpu_count(logical=True),
            "cpu_physical": psutil.cpu_count(logical=False),
            "ram_gb": round(psutil.virtual_memory().total / 1024**3, 1),
            "os": platform.platform(),
        },
        "software": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "threads": THREADS,
        },
        "model": {
            "name": "mobilenet_v3_small",
            "weights": "IMAGENET1K_V1",
            "weights_file": weights_file.name,
            "weights_sha256": sha256_file(weights_file) if weights_file.exists() else None,
            "feature_layer": f"features[:{FEATURE_LAYER}]",
            "feature_map_shape": feature_shape,
            "fine_tuning": False,
            "load_seconds": round(load_s, 2),
        },
        "data": {
            "category": CATEGORY,
            "split": "official train/good (normal görüntüler)",
            "seed": SEED,
            "warmup_images": WARMUP,
            "measured_images": MEASURED,
            "input_size": INPUT_SIZE,
            "batch_size": 1,
        },
        "timings": {
            "read_preprocess": _summary(read_times),
            "encoder": _summary(encode_times),
            "patch_nn_fit_seconds": round(fit_s, 4),
            "patch_nn_query": _summary(query_times),
            "per_image_total": _summary(per_image),
        },
        "patch_bank": {"patches": int(len(bank)), "dim": int(bank.shape[1]),
                       "max_patches": MAX_BANK_PATCHES, "source_images": half},
        "peak_rss_mb": round(peak_rss / 1024**2, 1),
        "nfr_06_target": "tek görüntü p95 <= 10 s",
    }
    out = root / "docs" / "pilot" / "cpu_pilot_s1.json"
    write_json_atomic(result, out)
    print(json.dumps(result["timings"], indent=1, ensure_ascii=False))
    print(f"Tepe RSS: {result['peak_rss_mb']} MB → {out}")


if __name__ == "__main__":
    main()
