"""Hata enjeksiyonu: veri kontrollerinin bilinen bozuklukları yakalayıp yakalamadığını ölçer.

needs §13 "Veri kalite aracı: enjeksiyon türüne göre precision/recall ve yanlış alarm".

Kaynak görüntülerden kontrollü bozuk kopyalar üretilir: kesik dosya, yanlış boyut, bulanık,
karanlık ve neredeyse aynı kopya. Değişmemiş kopyalar da yanlış alarm ölçümü için eklenir.
Üretilen dosyalar ``data/derived`` altına (git dışı) yazılır; ham veriye dokunulmaz.
"""

from __future__ import annotations

import random
import shutil
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, UnidentifiedImageError

from adapt_vision.agents.data_checks import measure_quality, quality_flags
from adapt_vision.data.phash import distance, thumbnail_vector

INJECTION_TYPES = ("truncated", "wrong_size", "blurred", "dark", "near_duplicate")
DETECTS = {
    "truncated": "decode_error",
    "wrong_size": "unexpected_size",
    "blurred": "blur_warning",
    "dark": "underexposed",
    "near_duplicate": "near_duplicate",
}


def build_fixture(sources: list[Path], out_dir: Path, seed: int) -> list[dict[str, Any]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    items = []
    for index, source in enumerate(sources):
        with Image.open(source) as image:
            rgb = image.convert("RGB")
        base = f"{index:03}"
        clean = out_dir / f"{base}_clean.png"
        shutil.copyfile(source, clean)
        items.append({"path": clean, "injected": "clean", "source": source})

        truncated = out_dir / f"{base}_truncated.png"
        data = source.read_bytes()
        truncated.write_bytes(data[: max(32, len(data) // rng.randint(3, 6))])
        items.append({"path": truncated, "injected": "truncated", "source": source})

        wrong = out_dir / f"{base}_wrong_size.png"
        rgb.resize((rgb.width // 2, rgb.height // 2)).save(wrong)
        items.append({"path": wrong, "injected": "wrong_size", "source": source})

        blurred = out_dir / f"{base}_blurred.png"
        rgb.filter(ImageFilter.GaussianBlur(max(6, rgb.width // 40))).save(blurred)
        items.append({"path": blurred, "injected": "blurred", "source": source})

        dark = out_dir / f"{base}_dark.png"
        ImageEnhance.Brightness(rgb).enhance(0.05).save(dark)
        items.append({"path": dark, "injected": "dark", "source": source})

        # Kalibrasyondaki kopyadan (parlaklık ×1,04 + JPEG) FARKLI ama aynı sınıftan zararsız
        # bir düzenleme: parlaklık ×0,96 + hafif piksel gürültüsü (σ = 2). Hizalı kopyadır;
        # kırpma/kaydırma gibi hizasız kopyalar bu ölçünün sınırı dışındadır (rapora yazılır).
        near = out_dir / f"{base}_near_duplicate.png"
        noisy = np.asarray(ImageEnhance.Brightness(rgb).enhance(0.96), dtype=np.float32)
        noisy += np.random.default_rng(seed + index).normal(0, 2, noisy.shape)
        Image.fromarray(noisy.clip(0, 255).astype(np.uint8)).save(near)
        items.append({"path": near, "injected": "near_duplicate", "source": source})
    return items


def _detected(item: dict[str, Any], reference_size: tuple[int, int],
              threshold: float) -> set[str]:
    found: set[str] = set()
    try:
        with Image.open(item["path"]) as image:
            image.load()
            rgb = image.convert("RGB")
    except (UnidentifiedImageError, OSError):
        return {"decode_error"}
    if rgb.size != reference_size:
        found.add("unexpected_size")
    found.update(quality_flags(measure_quality(rgb)))
    if item["injected"] == "near_duplicate":
        # Yakın tekrar kontrolü kaynakla karşılaştırma gerektirir. Temiz kopya kaynağının
        # birebir aynısı olduğu için onunla karşılaştırılmaz (yanlış alarm sayılmaz).
        with Image.open(item["source"]) as source:
            gap = distance(thumbnail_vector(rgb), thumbnail_vector(source.convert("RGB")))
        if gap <= threshold:
            found.add("near_duplicate")
    return found


def score_fixture(items: list[dict[str, Any]], reference_size: tuple[int, int],
                  threshold: float) -> dict[str, Any]:
    """Her enjeksiyon türü için yakalama oranı (recall), kesinlik (precision) ve temiz
    kopyalarda yanlış alarm sayısı."""
    detections = [(_detected(item, reference_size, threshold), item["injected"]) for item in items]
    scores: dict[str, Any] = {}
    for injected in INJECTION_TYPES:
        issue = DETECTS[injected]
        positives = [found for found, kind in detections if kind == injected]
        caught = sum(1 for found in positives if issue in found)
        flagged = sum(1 for found, _ in detections if issue in found)
        scores[injected] = {
            "n": len(positives), "caught": caught,
            "recall": caught / len(positives) if positives else None,
            "precision": caught / flagged if flagged else None,
        }
    clean = [found for found, kind in detections if kind == "clean"]
    scores["clean"] = {"n": len(clean), "false_alarms": sum(1 for found in clean if found)}
    return scores
