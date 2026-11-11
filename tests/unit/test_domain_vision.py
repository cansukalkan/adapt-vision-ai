from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.domain.vision import ModelVersion, Prediction

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_model_version_records_preprocessing_and_threshold_source():
    mv = ModelVersion(id="model_1", run_id="run_1", family="patchcore", weights_uri=None,
                      weights_sha256=None, preprocessing={"image_size": 256}, created_at=NOW)
    assert mv.threshold is None and mv.threshold_source is None
    with pytest.raises(ValidationError):
        ModelVersion(id="m", run_id="r", family="unknown_family", weights_uri=None,
                     weights_sha256=None, preprocessing={}, created_at=NOW)
    with pytest.raises(ValidationError, match="threshold"):
        ModelVersion(id="m", run_id="r", family="patchcore", weights_uri=None, weights_sha256=None,
                     preprocessing={}, threshold=0.5, created_at=NOW)


def test_prediction_abstention_requires_reason():
    Prediction(id="p1", asset_id="img_1", model_id="model_1", score=0.7, map_uri="maps/p1.npy")
    with pytest.raises(ValidationError, match="abstention"):
        Prediction(id="p1", asset_id="img_1", model_id="m", score=0.1, map_uri=None,
                   abstention=True)


def test_model_family_includes_classic_reference():
    """needs §7.1: klasik referans ayrı bir aile olarak kaydedilir."""
    mv = ModelVersion(id="m", run_id="r", family="classic", weights_uri=None, weights_sha256=None,
                      preprocessing={}, created_at=NOW)
    assert mv.family == "classic"
