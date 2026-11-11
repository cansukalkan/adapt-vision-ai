"""Tek deney koşusu (needs §11.4 `run_isolated`, §12.2, §13).

Model train'de fit edilir. Değerlendirme dev_search'te, temiz koşulda ve dev bozulma
koşullarında yapılır. dev_confirm okunmaz; final test pakette yoktur; görülmemiş (heldout)
bozulmalar reddedilir. Eşik yalnız temiz dev_search'te seçilir ve bozulmuş koşullara aynen
uygulanır (needs §7.2). Bütün maliyet `ResourceMeter` ile ölçülür; başarısız koşu da maliyet
kaydı bırakır (needs §11.4). Saf metrik fonksiyonları `evaluation` paketinden gelir (spec §2 notu).
"""

from __future__ import annotations

import json
import math
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image

from adapt_vision.analysis.drift import DriftConfig, drift_summary, pca_features
from adapt_vision.analysis.error_profile import error_profile
from adapt_vision.analysis.quality_profile import quality_profile, quality_table
from adapt_vision.data.bundle import BundleContents
from adapt_vision.data.corruptions import (
    CORRUPTION_VERSION,
    CorruptionSpec,
    apply_corruption,
    catalog_sha256,
    corruption_run,
    require_dev,
)
from adapt_vision.data.preprocess import preprocess_eval, preprocess_train
from adapt_vision.data.quality import QUALITY_FEATURES
from adapt_vision.domain.enums import Split, TopLabel
from adapt_vision.domain.vision import ModelVersion
from adapt_vision.evaluation.bootstrap import group_bootstrap
from adapt_vision.evaluation.metrics import (
    average_precision,
    image_auroc,
    threshold_max_f1,
    threshold_metrics,
)
from adapt_vision.evaluation.pixel import aupro, pixel_auroc, to_eval_resolution
from adapt_vision.execution.catalog import ExperimentConfig, adapter_config
from adapt_vision.execution.environment import capture_environment
from adapt_vision.execution.resources import ResourceMeter
from adapt_vision.storage.atomic import json_bytes
from adapt_vision.storage.hashing import content_id
from adapt_vision.vision.base import load_rgb

IMAGE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png"})


@dataclass(frozen=True)
class ModelAssets:
    """Ağdan gelen, hash'i kaydedilen dış girdiler (ADR-010)."""

    teacher_dir: Path | None = None
    penalty_paths: tuple[Path, ...] = ()


def image_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.rglob("*")
                  if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)


def build_model(config: ExperimentConfig, *, seed: int, assets: ModelAssets):
    cfg = adapter_config(config)
    if config.family == "patchcore":
        from adapt_vision.vision.patchcore import PatchCoreAdapter

        return PatchCoreAdapter(cfg, seed=seed)
    if config.family == "efficientad":
        from adapt_vision.vision.efficientad import EfficientAdAdapter

        teacher = None
        if assets.teacher_dir is not None:
            teacher = assets.teacher_dir / f"pretrained_teacher_{cfg.model_size}.pth"
        return EfficientAdAdapter(cfg, seed=seed, teacher_weights=teacher,
                                  penalty_paths=assets.penalty_paths)
    from adapt_vision.vision.classic import ClassicAdapter

    return ClassicAdapter(cfg, seed=seed)


def _planned_device(config: ExperimentConfig) -> str:
    if config.family == "classic":
        return "cpu"
    name = str(config.model.get("device", "auto"))
    if name == "auto":
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    return "cuda" if name.startswith("cuda") else "cpu"


def _finite(obj: Any) -> Any:
    """JSON'a NaN/inf ve NumPy skaleri girmez (json_bytes allow_nan=False)."""
    if isinstance(obj, dict):
        return {k: _finite(v) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [_finite(v) for v in obj]
    if isinstance(obj, np.generic):
        obj = obj.item()
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def _mask_for(root: Path, row, shape: tuple[int, int]) -> np.ndarray | None:
    if row.top_label != TopLabel.ANOMALY.value:
        return np.zeros(shape, dtype=bool)
    if not isinstance(row.mask_uri, str):
        return None  # maskesiz kusur: piksel metriklerine girmez
    with Image.open(root / row.mask_uri) as m:
        return np.asarray(m.convert("L")) > 0


def _condition_metrics(labels, scores, groups, outputs, masks, threshold, localizes,
                       n_bootstrap, seed) -> dict[str, Any]:
    n_pos = int(labels.sum())
    res: dict[str, Any] = {"n_pos": n_pos, "n_neg": int(len(labels) - n_pos)}
    if n_pos and res["n_neg"]:
        res["image_auroc"] = image_auroc(labels, scores)
        res["image_auprc"] = average_precision(labels, scores)
        try:
            res["image_auroc_ci"] = group_bootstrap(labels, scores, groups, image_auroc,
                                                    n_resamples=n_bootstrap,
                                                    seed=seed).as_dict()
        except ValueError:
            res["image_auroc_ci"] = None
        if threshold is not None:
            res["at_threshold"] = threshold_metrics(labels, scores, threshold)
    else:
        res["image_auroc"] = None
        res["auroc_undefined_reason"] = f"tek sınıf (pozitif={n_pos}, negatif={res['n_neg']})"
    if localizes:
        keep = [i for i, m in enumerate(masks) if m is not None]
        ms = [to_eval_resolution(outputs[i].anomaly_map, nearest=False) for i in keep]
        ks = [to_eval_resolution(masks[i].astype(np.float32), nearest=True) > 0.5 for i in keep]
        if ks and any(k.any() for k in ks) and any((~k).any() for k in ks):
            res["pixel_auroc"] = pixel_auroc(ms, ks)
            res["aupro"] = aupro(ms, ks)
            res["n_pixel_images"] = len(keep)
    return res


def _embedding_drift(embedder, imgs, ref_emb) -> dict[str, Any] | None:
    if embedder is None:
        return None
    ref, tgt = pca_features(ref_emb, embedder.embed(imgs))
    report = drift_summary(ref, tgt, list(ref.columns), DriftConfig())
    return {**report.as_dict(), "embedder": embedder.id}


def _run(contents, train, dev, config, seed, out_dir, conditions, assets, embedder,
         n_bootstrap, run_id, started) -> dict[str, Any]:
    model = build_model(config, seed=seed, assets=assets)
    train_raw = [load_rgb(contents.root / u) for u in train.raw_uri]
    fit_images = preprocess_train(train_raw, config.preprocess, seed=seed)
    fit = model.fit(fit_images)
    dev_raw = [load_rgb(contents.root / u) for u in dev.raw_uri]
    labels = (dev.top_label == TopLabel.ANOMALY.value).astype(int).to_numpy()
    group_of = {a.asset_id: a.group_id for a in contents.view.split.assignments}
    groups = dev.asset_id.map(group_of).tolist()
    masks = [_mask_for(contents.root, row, img.shape[:2])
             for row, img in zip(dev.itertuples(index=False), dev_raw, strict=True)]
    localizes = bool(getattr(model, "localizes", True))
    ref_quality = quality_table(zip(train.asset_id, train_raw, strict=True))
    ref_emb = embedder.embed(train_raw) if embedder is not None else None

    results: dict[str, Any] = {}
    drift: dict[str, Any] = {}
    profiles, runs = [], []
    threshold = None
    for spec in (None, *conditions):
        name = "clean" if spec is None else spec.name
        imgs = dev_raw if spec is None else [apply_corruption(im, spec) for im in dev_raw]
        if spec is not None:
            runs += [corruption_run(a, spec, now=started) for a in dev.asset_id]
        t0 = time.perf_counter()
        outputs = model.predict([preprocess_eval(im, config.preprocess) for im in imgs])
        predict_seconds = time.perf_counter() - t0
        scores = np.array([o.score for o in outputs])
        if spec is None and labels.min() != labels.max():
            threshold = threshold_max_f1(labels, scores)
        res = _condition_metrics(labels, scores, groups, outputs, masks, threshold, localizes,
                                 n_bootstrap, seed)
        res["predict_seconds"] = predict_seconds
        cond_dir = out_dir / "conditions" / name
        cond_dir.mkdir(parents=True, exist_ok=True)
        preds = dev[["asset_id", "category", "source_label"]].assign(
            label=labels, score=scores, condition=name)
        preds.to_parquet(cond_dir / "predictions.parquet", index=False)
        if threshold is not None:
            error_profile(preds, threshold).to_csv(cond_dir / "error_profile.csv", index=False)
        if spec is None and localizes:
            (out_dir / "maps").mkdir(exist_ok=True)
            for asset_id, out in zip(dev.asset_id, outputs, strict=True):
                small = to_eval_resolution(out.anomaly_map, nearest=False).astype(np.float16)
                np.save(out_dir / "maps" / f"{asset_id}.npy", small)
        quality = quality_table(zip(dev.asset_id, imgs, strict=True)).assign(condition=name)
        profiles.append(quality)
        q_report = drift_summary(ref_quality, quality, QUALITY_FEATURES, DriftConfig())
        q_report.features.to_csv(cond_dir / "drift.csv", index=False)
        drift[name] = {"quality": q_report.as_dict(),
                       "embedding": _embedding_drift(embedder, imgs, ref_emb)}
        results[name] = res

    weights_sha = model.save(out_dir / "model.bin")
    reference = ref_quality.assign(condition="train_reference")
    quality_profile(pd.concat([reference, *profiles]), ["condition"]).to_csv(
        out_dir / "quality_profile.csv", index=False)
    with (out_dir / "transform_runs.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for run in runs:
            fh.write(json.dumps(run.model_dump(mode="json"), sort_keys=True) + "\n")
    clean = results["clean"].get("image_auroc")
    robustness = {n: (r["image_auroc"] - clean
                      if clean is not None and r.get("image_auroc") is not None else None)
                  for n, r in results.items() if n != "clean"}
    mv = ModelVersion(
        id=content_id("model", run_id), run_id=run_id, family=config.family,
        weights_uri="model.bin", weights_sha256=weights_sha,
        preprocessing={"transform": "resize_pad_v1",
                       "preprocess": config.preprocess.model_dump(mode="json",
                                                                  exclude={"schema_version"}),
                       **config.model},
        threshold=threshold, threshold_source="dev_search" if threshold is not None else None,
        created_at=started,
    )
    (out_dir / "model_version.json").write_bytes(json_bytes(mv.model_dump(mode="json")))
    return {
        "model_id": mv.id, "n_train": len(train), "n_fit_images": len(fit_images),
        "n_dev": len(dev), "threshold": threshold,
        "fit": {"seconds": fit.seconds, "memory_bank_size": fit.memory_bank_size,
                "train_steps": fit.train_steps, "final_loss": fit.final_loss},
        "weights_sha256": weights_sha,
        "teacher_weights_sha256": getattr(model, "teacher_weights_sha256", None),
        "penalty_images": len(assets.penalty_paths),
        "results": results, "robustness_delta_auroc": robustness, "drift": drift,
    }


def run_experiment(
    contents: BundleContents,
    *,
    category: str,
    config: ExperimentConfig,
    seed: int,
    out_dir: Path,
    conditions: Sequence[CorruptionSpec] = (),
    assets: ModelAssets | None = None,
    embedder=None,
    n_bootstrap: int = 2000,
) -> dict[str, Any]:
    for spec in conditions:
        require_dev(spec)
    names = [c.name for c in conditions]
    if len(set(names)) != len(names):
        raise ValueError("koşullar benzersiz olmalı")
    idx = contents.index[contents.index.category == category]
    train = idx[idx.split == Split.TRAIN.value].sort_values("asset_id")
    dev = idx[idx.split == Split.DEV_SEARCH.value].sort_values("asset_id")
    if train.empty or dev.empty:
        raise ValueError(f"{category}: train veya dev_search boş")
    split_id = contents.view.split.id
    run_id = content_id("run", split_id, category, config.key(), str(seed), catalog_sha256(),
                        ",".join(names))
    out_dir.mkdir(parents=True, exist_ok=True)
    started = datetime.now(UTC)
    base = {
        "run_id": run_id, "category": category, "family": config.family, "seed": seed,
        "config": config.model_dump(mode="json"), "config_key": config.key(),
        "split_id": split_id, "split_used": Split.DEV_SEARCH.value,
        "dataset_version": contents.manifest.manifest_id,
        "research_split_sha256": contents.view.full_split_sha256,
        "corruption_version": CORRUPTION_VERSION, "corruption_catalog_sha256": catalog_sha256(),
        "conditions": names, "started_at": started.isoformat(),
    }
    meter = ResourceMeter(device=_planned_device(config), storage_dir=out_dir)
    try:
        with meter:
            body = _run(contents, train, dev, config, seed, out_dir, conditions,
                        assets or ModelAssets(), embedder, n_bootstrap, run_id, started)
    except Exception as exc:
        failure = {**base, "status": "failed", "error": f"{type(exc).__name__}: {exc}",
                   "resources": meter.usage.model_dump(mode="json"),
                   "environment": capture_environment()}
        (out_dir / "metrics.json").write_bytes(json_bytes(_finite(failure)))
        raise
    metrics = _finite({**base, "status": "ok", **body,
                       "resources": meter.usage.model_dump(mode="json"),
                       "environment": capture_environment()})
    (out_dir / "metrics.json").write_bytes(json_bytes(metrics))
    return metrics


def run_or_resume(contents: BundleContents, *, config: ExperimentConfig, out_dir: Path,
                  **kwargs: Any) -> dict[str, Any]:
    """Colab kopmasında tamamlanan koşuları yeniden yapmaz (aynı config_key + status=ok)."""
    path = out_dir / "metrics.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved.get("status") == "ok" and saved.get("config_key") == config.key():
            return saved
    return run_experiment(contents, config=config, out_dir=out_dir, **kwargs)
