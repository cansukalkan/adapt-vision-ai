from datetime import UTC, datetime

import pytest

from adapt_vision.data.split_guard import AccessProfile, SplitGuard
from adapt_vision.domain.data import SplitAssignment, SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import ErrorCode, SplitViolation

SV = SplitVersion(
    id="split_v1", dataset_version_id="ds_v1", seed=42, rules_hash="0" * 64,
    locked_at=datetime(2026, 11, 10, tzinfo=UTC),
    assignments=(
        SplitAssignment(asset_id="tr1", group_id="g1", split=Split.TRAIN),
        SplitAssignment(asset_id="dv1", group_id="g2", split=Split.DEV_SEARCH),
        SplitAssignment(asset_id="ft1", group_id="g3", split=Split.FINAL_TEST),
    ),
)


@pytest.fixture
def research():
    return SplitGuard(SV, AccessProfile.RESEARCH)


@pytest.mark.parametrize("split", [Split.TRAIN, Split.DEV_SEARCH, Split.DEV_CONFIRM])
def test_research_profile_reads_development_splits(research, split):
    research.check(split)


def test_research_profile_cannot_list_final_test(research):
    """FR-14: araştırma süreci final test örneklerini göremez."""
    with pytest.raises(SplitViolation) as exc:
        research.assets_for(Split.FINAL_TEST)
    assert exc.value.code is ErrorCode.SPLIT_VIOLATION


def test_research_profile_cannot_resolve_final_asset(research):
    with pytest.raises(SplitViolation):
        research.split_of("ft1")
    with pytest.raises(SplitViolation):
        research.require_allowed(["tr1", "ft1"])


def test_string_split_value_is_also_guarded(research):
    with pytest.raises(SplitViolation):
        research.check("final_test")


def test_evaluator_profile_reads_final_test():
    guard = SplitGuard(SV, AccessProfile.EVALUATOR)
    assert guard.assets_for(Split.FINAL_TEST) == ("ft1",)
    assert guard.split_of("ft1") is Split.FINAL_TEST


def test_unknown_asset_is_treated_as_violation(research):
    """Araştırma görünümünde final kimlikleri yoktur; bilinmeyen varlık da reddedilir."""
    with pytest.raises(SplitViolation):
        research.split_of("never_seen")
