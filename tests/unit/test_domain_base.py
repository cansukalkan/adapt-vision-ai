from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.enums import DefectLabel, Split, TopLabel
from adapt_vision.domain.errors import AdaptError, ErrorCode, SplitViolation


class _Probe(DomainModel):
    probe_id: Identifier
    at: UtcDatetime
    digest: Sha256


GOOD_SHA = "a" * 64


def test_aware_datetime_is_normalized_to_utc():
    istanbul = timezone(timedelta(hours=3))
    p = _Probe(probe_id="p1", at=datetime(2026, 11, 10, 12, 0, tzinfo=istanbul), digest=GOOD_SHA)
    assert p.at == datetime(2026, 11, 10, 9, 0, tzinfo=UTC)
    assert p.at.utcoffset() == timedelta(0)


def test_naive_datetime_is_rejected():
    with pytest.raises(ValidationError):
        _Probe(probe_id="p1", at=datetime(2026, 11, 10, 12, 0), digest=GOOD_SHA)


@pytest.mark.parametrize("bad", ["A" * 64, "a" * 63, "g" * 64, ""])
def test_sha256_requires_lowercase_hex_64(bad):
    with pytest.raises(ValidationError):
        _Probe(probe_id="p1", at=datetime.now(UTC), digest=bad)


@pytest.mark.parametrize("bad", ["", "_x", "a b", "a/b", "x" * 129])
def test_identifier_rejects_unsafe_values(bad):
    with pytest.raises(ValidationError):
        _Probe(probe_id=bad, at=datetime.now(UTC), digest=GOOD_SHA)


def test_domain_model_forbids_extra_fields_and_is_frozen():
    with pytest.raises(ValidationError):
        _Probe(probe_id="p1", at=datetime.now(UTC), digest=GOOD_SHA, extra=1)
    p = _Probe(probe_id="p1", at=datetime.now(UTC), digest=GOOD_SHA)
    with pytest.raises(ValidationError):
        p.probe_id = "p2"
    assert p.schema_version == "1.0"


def test_label_and_split_vocabularies_match_needs():
    assert {m.value for m in TopLabel} == {"normal", "anomaly", "unknown"}
    assert {m.value for m in DefectLabel} == {
        "crack", "corrosion", "deformation", "scratch", "other", "unknown_anomaly"
    }
    assert [m.value for m in Split] == ["train", "dev_search", "dev_confirm", "final_test"]


def test_error_codes_match_needs_section_17():
    """Her kodun kaynağı belgeli: needs §17 (+ spec §4 IDEMPOTENCY_CONFLICT), ADR-011 §2/§7."""
    needs_17 = {"INVALID_SCHEMA", "QUALITY_BLOCKED", "SPLIT_VIOLATION", "BUDGET_EXCEEDED",
                "INSUFFICIENT_EVIDENCE", "TOOL_TIMEOUT", "ARTIFACT_MISMATCH",
                "IDEMPOTENCY_CONFLICT"}
    adr_011 = {"PERMISSION_DENIED", "STALE_STATE"}
    assert {c.value for c in ErrorCode} == needs_17 | adr_011


def test_adapt_error_serializes_structured_payload():
    err = SplitViolation("final_test yasak", {"profile": "research"})
    assert isinstance(err, AdaptError)
    assert err.code is ErrorCode.SPLIT_VIOLATION
    assert err.to_dict() == {
        "code": "SPLIT_VIOLATION", "message": "final_test yasak", "details": {"profile": "research"}
    }
