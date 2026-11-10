"""Baseline koşusu: train'de fit, yalnız dev_search'te değerlendirme (needs §5.3, §7.3, §12.4).

`dev_confirm` bu aşamada hiç okunmaz; final test pakette zaten yoktur.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from adapt_vision.analysis.error_profile import error_profile
from adapt_vision.data.bundle import BundleContents
from adapt_vision.domain.enums import Split, TopLabel
from adapt_vision.domain.vision import ModelVersion, Prediction
from adapt_vision.evaluation.metrics import confusion_at, image_auroc, threshold_max_f1
from adapt_vision.execution.environment import capture_environment
from adapt_vision.storage.atomic import json_bytes
from adapt_vision.storage.hashing import content_id, sha256_json
from adapt_vision.vision.base import load_rgb
from adapt_vision.vision.patchcore import PatchCoreAdapter, PatchCoreConfig


def run_baseline(
    contents: BundleContents, *, category: str, config: PatchCoreConfig, seed: int, out_dir: Path
) -> dict[str, Any]:
    idx = contents.index[contents.index.category == category]
    train = idx[idx.split == Split.TRAIN.value].sort_values("asset_id")
    dev = idx[idx.split == Split.DEV_SEARCH.value].sort_values("asset_id")
    if train.empty or dev.empty:
        raise ValueError(f"{category}: train veya dev_search boş")
    split_id = contents.view.split.id
    run_id = content_id("run", split_id, category, "patchcore",
                        sha256_json(config.model_dump(mode="json")), str(seed))
    out_dir.mkdir(parents=True, exist_ok=True)
    started = datetime.now(UTC)

    model = PatchCoreAdapter(config, seed=seed)
    fit = model.fit([load_rgb(contents.root / u) for u in train.raw_uri])
    t0 = time.perf_counter()
    outputs = model.predict([load_rgb(contents.root / u) for u in dev.raw_uri])
    predict_seconds = time.perf_counter() - t0

    labels = (dev.top_label == TopLabel.ANOMALY.value).astype(int).to_numpy()
    scores = np.array([o.score for o in outputs])
    preds = dev[["asset_id", "category", "source_label"]].assign(label=labels, score=scores)
    preds.to_parquet(out_dir / "predictions.parquet", index=False)
    weights_sha = model.save(out_dir / "model.pt")

    n_pos, n_neg = int(labels.sum()), int(len(labels) - labels.sum())
    auroc = threshold = confusion = reason = None
    if n_pos and n_neg:
        auroc = image_auroc(labels, scores)
        threshold = threshold_max_f1(labels, scores)
        confusion = confusion_at(labels, scores, threshold)
        error_profile(preds, threshold).to_csv(out_dir / "error_profile.csv", index=False)
    else:
        reason = f"dev_search tek sınıf içeriyor (pozitif={n_pos}, negatif={n_neg})"

    model_id = content_id("model", run_id)
    mv = ModelVersion(
        id=model_id, run_id=run_id, family="patchcore", weights_uri="model.pt",
        weights_sha256=weights_sha,
        preprocessing={"transform": "resize_pad_v1", "normalization": "imagenet",
                       **config.model_dump(mode="json", exclude={"schema_version"})},
        threshold=threshold, threshold_source="dev_search" if threshold is not None else None,
        created_at=started,
    )
    (out_dir / "model_version.json").write_bytes(json_bytes(mv.model_dump(mode="json")))
    (out_dir / "maps").mkdir(exist_ok=True)
    with (out_dir / "predictions.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row, out in zip(preds.itertuples(index=False), outputs, strict=True):
            map_uri = f"maps/{row.asset_id}.npy"
            np.save(out_dir / map_uri, out.anomaly_map.astype(np.float16))
            pred = Prediction(id=content_id("pred", model_id, row.asset_id),
                              asset_id=row.asset_id, model_id=model_id, score=float(row.score),
                              map_uri=map_uri)
            fh.write(json.dumps(pred.model_dump(mode="json"), sort_keys=True) + "\n")

    metrics: dict[str, Any] = {
        "run_id": run_id, "model_id": model_id, "category": category, "seed": seed,
        "split_id": split_id, "split_used": Split.DEV_SEARCH.value,
        "dataset_version": contents.manifest.manifest_id,
        "research_split_sha256": contents.view.full_split_sha256,
        "n_train": len(train), "n_dev": len(dev), "n_pos": n_pos, "n_neg": n_neg,
        "image_auroc": auroc, "auroc_undefined_reason": reason, "threshold": threshold,
        "confusion": confusion, "memory_bank_size": fit.memory_bank_size,
        "fit_seconds": fit.seconds, "predict_seconds": predict_seconds,
        "weights_sha256": weights_sha, "config": config.model_dump(mode="json"),
        "started_at": started.isoformat(), "environment": capture_environment(),
    }
    (out_dir / "metrics.json").write_bytes(json_bytes(metrics))
    return metrics
