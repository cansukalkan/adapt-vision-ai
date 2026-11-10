import json
from datetime import UTC, datetime

import pandas as pd
import pytest

pytest.importorskip("anomalib")

from adapt_vision.data.bundle import build_research_bundle, extract_bundle  # noqa: E402
from adapt_vision.data.pipeline import PrepareConfig, prepare_mvtec  # noqa: E402
from adapt_vision.domain.vision import ModelVersion  # noqa: E402
from adapt_vision.execution.baseline import run_baseline  # noqa: E402
from adapt_vision.vision.patchcore import PatchCoreConfig  # noqa: E402

AT = datetime(2026, 11, 10, tzinfo=UTC)
CFG = PatchCoreConfig(backbone="resnet18", pre_trained=False, image_size=32, coreset_ratio=0.5,
                      batch_size=4, device="cpu")


@pytest.fixture
def contents(mvtec_settings, tmp_path):
    prepare_mvtec(mvtec_settings, PrepareConfig(
        categories=("bottle", "metal_nut"), archive_sha256="c" * 64, acquired_at=AT, seed=42,
        max_distance=4, split_id="split_b"), trace_id="t", now=AT)
    return extract_bundle(build_research_bundle(mvtec_settings, "split_b"), tmp_path / "bundle")


def test_baseline_writes_traceable_outputs(contents, tmp_path):
    out = tmp_path / "run_bottle"
    metrics = run_baseline(contents, category="bottle", config=CFG, seed=0, out_dir=out)
    assert metrics["split_used"] == "dev_search" and metrics["n_train"] == 3
    assert metrics["n_pos"] >= 1 and metrics["n_neg"] >= 1
    assert 0.0 <= metrics["image_auroc"] <= 1.0
    preds = pd.read_parquet(out / "predictions.parquet")
    assert set(preds.columns) >= {"asset_id", "category", "source_label", "label", "score"}
    assert all((out / "maps" / f"{a}.npy").is_file() for a in preds.asset_id)
    mv = ModelVersion.model_validate_json((out / "model_version.json").read_text(encoding="utf-8"))
    assert mv.threshold_source == "dev_search" and mv.weights_sha256 == metrics["weights_sha256"]
    saved = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert saved["dataset_version"] == contents.manifest.manifest_id
    assert saved["research_split_sha256"] == contents.view.full_split_sha256
    assert (out / "error_profile.csv").is_file()
    dev_confirm = set(contents.index[contents.index.split == "dev_confirm"].asset_id)
    assert dev_confirm.isdisjoint(preds.asset_id)  # dev_confirm dokunulmaz (needs §12.4)


def test_single_class_dev_split_reports_undefined_auroc(contents, tmp_path):
    """needs §21: tek sınıflı değerlendirmede AUROC uydurulmaz."""
    metrics = run_baseline(contents, category="metal_nut", config=CFG, seed=0,
                           out_dir=tmp_path / "run_nut")
    assert metrics["image_auroc"] is None and "tek sınıf" in metrics["auroc_undefined_reason"]
    assert metrics["threshold"] is None
