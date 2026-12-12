# ruff: noqa: E501  (rapor metin kalıpları)
"""Öncelik 5 / DEC-016: muayene doğruluğu araması (yalnız dev_search).

Adaylar (DEC-016 §2):
- A + C: WideResNet-50-2, girdi {256, 320, 448} × coreset {%1, %10} × k {1, 3, 9};
- D: omurga ensemble'ı (WRN-101-2 + ResNeXt-101 32×8d + DenseNet-201), 320, coreset %1, k {1, 3, 9}.
  Görüntü skoru = her omurganın skoru, kendi referans skorlarıyla z-normalize edilip ortalanır.

Bu betik dev_confirm'e ve final_test'e DOKUNMAZ (SplitGuard + yalnız dev_search okunur).
Seçim ve dev_confirm doğrulaması ayrı adımdır (--select / --confirm).

Çalıştırma:  uv run python scripts/accuracy_search_v4.py            (eksik hücreleri ölçer)
             uv run python scripts/accuracy_search_v4.py --stage A  (yalnız tek omurga adayları)
Çıktı:       reports/model_search/v4_accuracy_search.json
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from dataclasses import replace
from datetime import UTC, datetime

import numpy as np

from adapt_vision.config import get_settings
from adapt_vision.evaluation.metrics import image_metrics
from adapt_vision.evaluation.model_search import labelled
from adapt_vision.files import write_json_atomic

ROOT = get_settings().project_root
OUT = ROOT / "reports" / "model_search" / "v4_accuracy_search.json"
CATEGORIES = ("bottle", "cable", "capsule", "carpet", "grid", "hazelnut", "leather", "metal_nut",
              "pill", "screw", "tile", "toothbrush", "transistor", "wood", "zipper")
SIZES = (256, 320, 448)
CORESETS = (0.01, 0.10)
KS = (1, 3, 9)
ENSEMBLE = ("wrn101", "resnext101", "densenet201")
ENSEMBLE_SIZE, ENSEMBLE_CORESET = 320, 0.01
TIMING_IMAGES = 8


def bank_name(backbone: str, size: int, coreset: float) -> str:
    return f"{backbone}-{size}-c{int(round(coreset * 100)):02d}"


def single_candidates() -> list[tuple[str, str, int, float]]:
    return [("wrn50", bank_name("wrn50", s, c), s, c) for s in SIZES for c in CORESETS]


def ensemble_banks() -> list[tuple[str, str, int, float]]:
    return [(b, bank_name(b, ENSEMBLE_SIZE, ENSEMBLE_CORESET), ENSEMBLE_SIZE, ENSEMBLE_CORESET) for b in ENSEMBLE]


def measure_bank(analyzer, paths, category: str, backbone: str, size: int, coreset: float) -> dict:
    """Bir bankanın dev_search skorları (k = 1, 3, 9) ve referans skorları."""
    from adapt_vision.vision.patchcore import (
        PatchCoreConfig,
        PatchCoreEncoder,
        features_for,
        fit,
        split_train,
    )

    config = replace(PatchCoreConfig(input_size=size), coreset_ratio=coreset, backbone=backbone)
    encoder = PatchCoreEncoder(config)
    t0 = time.perf_counter()
    train = analyzer.train_paths(category)
    model = fit(category, train, encoder, paths.cache_dir)
    fit_seconds = time.perf_counter() - t0
    rows = labelled(analyzer.guard, category, "dev_search")
    _, ref_paths = split_train(train, config)
    out = {"bank_key": model.meta["key"], "memory_patches": model.meta["memory_patches"],
           "fit_seconds": round(fit_seconds, 1), "labels": [r[1] for r in rows],
           "defects": [r[2] for r in rows], "scores": {}, "reference": {}, "score_ms": {}}
    feats = []
    for path, _, _ in rows:
        analyzer.guard.assert_research_access(path)  # final test → hata
        feats.append(features_for(encoder, path, paths.cache_dir))
    ref_feats = [features_for(encoder, p, paths.cache_dir) for p in ref_paths]
    for k in KS:
        t1 = time.perf_counter()
        out["scores"][str(k)] = [model.score(f, k)[0] for f in feats]
        out["score_ms"][str(k)] = round((time.perf_counter() - t1) * 1000 / max(len(feats), 1), 1)
        out["reference"][str(k)] = [model.score(f, k)[0] for f in ref_feats]
    # Özellik çıkarma süresi: önbellekten bağımsız, birkaç görüntüde doğrudan ölçülür.
    from PIL import Image
    t2 = time.perf_counter()
    for path, _, _ in rows[:TIMING_IMAGES]:
        with Image.open(path) as image:
            encoder.extract(image)
    out["extract_ms"] = round((time.perf_counter() - t2) * 1000 / min(TIMING_IMAGES, len(rows)), 1)
    return out


def candidate_rows(state: dict) -> list[dict]:
    """Bankalardan aday hücreleri: (aday, ürün) → AUROC ve görüntü başına süre."""
    rows = []
    for category in CATEGORIES:
        banks = state["banks"].get(category, {})
        for _, name, size, coreset in single_candidates():
            bank = banks.get(name)
            if not bank:
                continue
            for k in KS:
                scores = bank["scores"][str(k)]
                rows.append({"candidate": f"{name}-k{k}", "group": "A+C", "category": category,
                             "size": size, "coreset": coreset, "k": k, "backbone": "wrn50",
                             "auroc": image_metrics(bank["labels"], scores)["auroc"],
                             "ms_per_image": round(bank["extract_ms"] + bank["score_ms"][str(k)], 1)})
        if all(name in banks for _, name, _, _ in ensemble_banks()):
            parts = [banks[name] for _, name, _, _ in ensemble_banks()]
            for k in KS:
                z = []
                for bank in parts:
                    ref = bank["reference"][str(k)]
                    mu, sd = statistics.mean(ref), statistics.pstdev(ref) or 1e-6
                    z.append([(s - mu) / sd for s in bank["scores"][str(k)]])
                scores = list(np.mean(np.array(z), axis=0))
                rows.append({"candidate": f"ens320-c01-k{k}", "group": "D", "category": category,
                             "size": ENSEMBLE_SIZE, "coreset": ENSEMBLE_CORESET, "k": k,
                             "backbone": "+".join(ENSEMBLE),
                             "auroc": image_metrics(parts[0]["labels"], scores)["auroc"],
                             "ms_per_image": round(sum(b["extract_ms"] + b["score_ms"][str(k)] for b in parts), 1)})
    return rows


def main() -> None:
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.vision.analyzer import Analyzer

    stage = sys.argv[sys.argv.index("--stage") + 1] if "--stage" in sys.argv else "AD"
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"banks": {}}
    paths = analyzer_paths(get_settings())
    analyzer = Analyzer(paths)
    plan = []
    if "A" in stage:
        plan += single_candidates()
    if "D" in stage:
        plan += ensemble_banks()
    for backbone, name, size, coreset in plan:
        for category in CATEGORIES:
            if name in state["banks"].get(category, {}):
                continue
            t0 = time.perf_counter()
            bank = measure_bank(analyzer, paths, category, backbone, size, coreset)
            state["banks"].setdefault(category, {})[name] = bank
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            write_json_atomic(state, OUT)
            auroc = image_metrics(bank["labels"], bank["scores"]["1"])["auroc"]
            print(f"{name:22} {category:11} dev_search AUROC(k=1) {auroc:.3f} · "
                  f"{bank['extract_ms']:.0f} ms/görüntü · {time.perf_counter() - t0:.0f} sn", flush=True)
    rows = candidate_rows(state)
    means = {}
    for row in rows:
        means.setdefault(row["candidate"], []).append(row["auroc"])
    for name, values in sorted(means.items(), key=lambda kv: -statistics.mean(kv[1])):
        print(f"{name:22} {len(values):2} ürün · ort. dev_search AUROC {statistics.mean(values):.4f}")


if __name__ == "__main__":
    main()
