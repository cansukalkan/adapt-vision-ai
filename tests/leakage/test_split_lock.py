from datetime import UTC, datetime

import pytest

from adapt_vision.config import ConfigError, Settings
from adapt_vision.data.split_lock import (
    final_split_path,
    load_full_split,
    load_research_split,
    lock_split,
    research_split_path,
)
from adapt_vision.domain.data import SplitAssignment, SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import ArtifactMismatch

SV = SplitVersion(
    id="split_v1", dataset_version_id="ds_raw", seed=42, rules_hash="0" * 64,
    locked_at=datetime(2026, 11, 10, tzinfo=UTC),
    assignments=(
        SplitAssignment(asset_id="img_train", group_id="g1", split=Split.TRAIN),
        SplitAssignment(asset_id="img_dev", group_id="g2", split=Split.DEV_SEARCH),
        SplitAssignment(asset_id="img_final_secret", group_id="g3", split=Split.FINAL_TEST),
    ),
)


@pytest.fixture
def settings(tmp_path):
    return Settings(data_root=tmp_path / "data", final_root=tmp_path / "final")


def test_research_side_never_contains_final_ids(settings):
    """FR-14 / needs §19.2: veri kökündeki hiçbir dosya final kimliği içermez."""
    locked = lock_split(SV, settings)
    assert final_split_path(settings, "split_v1").is_file()
    for path in settings.data_root.rglob("*"):
        if path.is_file():
            assert b"img_final_secret" not in path.read_bytes(), path
    view = load_research_split(settings, "split_v1")
    assert view == locked.view and view.split.assets_in(Split.FINAL_TEST) == ()
    assert {a.asset_id for a in view.split.assignments} == {"img_train", "img_dev"}


def test_lock_is_idempotent_and_full_split_verifies_commitment(settings):
    first = lock_split(SV, settings)
    assert lock_split(SV, settings) == first
    assert load_full_split(settings, "split_v1") == SV
    path = final_split_path(settings, "split_v1")
    path.write_bytes(path.read_bytes().replace(b"img_dev", b"img_dex"))
    with pytest.raises(ArtifactMismatch):
        load_full_split(settings, "split_v1")


def test_lock_requires_final_root(tmp_path):
    with pytest.raises(ConfigError):
        lock_split(SV, Settings(data_root=tmp_path / "d"))
    assert not research_split_path(Settings(data_root=tmp_path / "d"), "split_v1").exists()
