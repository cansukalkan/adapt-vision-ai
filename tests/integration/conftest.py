from datetime import UTC, datetime

import pytest

from adapt_vision.data.bundle import build_research_bundle, extract_bundle
from adapt_vision.data.pipeline import PrepareConfig, prepare_mvtec

AT = datetime(2026, 11, 10, tzinfo=UTC)


@pytest.fixture
def contents(mvtec_settings, tmp_path):
    prepare_mvtec(mvtec_settings, PrepareConfig(
        categories=("bottle", "metal_nut"), archive_sha256="c" * 64, acquired_at=AT, seed=42,
        max_distance=4, split_id="split_b"), trace_id="t", now=AT)
    return extract_bundle(build_research_bundle(mvtec_settings, "split_b"), tmp_path / "bundle")
