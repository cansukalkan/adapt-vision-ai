from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.domain.data import (
    Annotation,
    Asset,
    DatasetVersion,
    Source,
    SplitAssignment,
    SplitVersion,
    TransformRun,
)
from adapt_vision.domain.enums import AnnotationStatus, AssetType, DefectLabel, Split, TopLabel

NOW = datetime(2026, 11, 10, tzinfo=UTC)
SHA = "0" * 64


def _asset(**kw):
    base = dict(
        id="img_00421", source_id="mvtec_ad", raw_uri="raw/bottle/000.png", sha256=SHA,
        mime="image/png", width=1024, height=1024, group_id="capture_group_021",
        asset_type=AssetType.IMAGE,
    )
    base.update(kw)
    return Asset(**base)


def _annotation(**kw):
    base = dict(
        id="ann_1", asset_id="img_00421", top_label=TopLabel.ANOMALY,
        defect_label=DefectLabel.CRACK, mask_available=True, mask_uri="gt/000_mask.png",
        mask_sha256=SHA, annotator="mvtec", guideline_version="mvtec_ad_official",
        status=AnnotationStatus.VERIFIED, label_source="dataset_official", created_at=NOW,
    )
    base.update(kw)
    return Annotation(**base)


def test_source_requires_license_and_aware_time():
    Source(id="mvtec_ad", uri="https://example.org/mvtec", acquisition_time=NOW,
           license_id="CC-BY-NC-SA-4.0", access_scope="public", source_version="1.0")
    with pytest.raises(ValidationError):
        Source(id="mvtec_ad", uri="u", acquisition_time=datetime(2026, 1, 1),
               license_id="x", access_scope="public", source_version="1")
    with pytest.raises(ValidationError):
        Source(id="mvtec_ad", uri="u", acquisition_time=NOW, license_id="",
               access_scope="public", source_version="1")


def test_asset_validates_hash_and_dimensions():
    assert _asset().equipment_id is None
    with pytest.raises(ValidationError):
        _asset(sha256="xyz")
    with pytest.raises(ValidationError):
        _asset(width=0)
    with pytest.raises(ValidationError):
        _asset(mime="application/pdf")


def test_missing_mask_is_not_a_normal_mask():
    ann = _annotation(mask_available=False, mask_uri=None, mask_sha256=None)
    assert ann.mask_available is False
    with pytest.raises(ValidationError, match="mask"):
        _annotation(mask_available=True, mask_uri=None, mask_sha256=None)
    with pytest.raises(ValidationError, match="mask"):
        _annotation(mask_available=False, mask_uri="gt/x.png", mask_sha256=SHA)


def test_defect_label_only_for_anomaly():
    _annotation(top_label=TopLabel.NORMAL, defect_label=None, mask_available=False,
                mask_uri=None, mask_sha256=None)
    with pytest.raises(ValidationError, match="defect_label"):
        _annotation(top_label=TopLabel.NORMAL, defect_label=DefectLabel.CRACK)


def _split(assignments):
    return SplitVersion(id="split_v1", dataset_version_id="ds_v1", seed=42, rules_hash=SHA,
                        assignments=tuple(assignments), locked_at=NOW)


def test_split_rejects_group_leakage_across_partitions():
    with pytest.raises(ValidationError, match="sızıntı"):
        _split([
            SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN),
            SplitAssignment(asset_id="a2", group_id="g1", split=Split.FINAL_TEST),
        ])


def test_split_rejects_duplicate_asset():
    with pytest.raises(ValidationError, match="birden fazla"):
        _split([
            SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN),
            SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN),
        ])


def test_split_queries():
    sv = _split([
        SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN),
        SplitAssignment(asset_id="a2", group_id="g1", split=Split.TRAIN),
        SplitAssignment(asset_id="a3", group_id="g2", split=Split.DEV_SEARCH),
    ])
    assert sv.assets_in(Split.TRAIN) == ("a1", "a2")
    assert sv.assets_in(Split.FINAL_TEST) == ()
    assert sv.split_of("a3") is Split.DEV_SEARCH
    with pytest.raises(KeyError):
        sv.split_of("missing")


def test_transform_run_and_dataset_version_require_lineage():
    TransformRun(id="tr_1", parent_asset_ids=("a1",), parameters={"size": 256},
                 code_hash="abc123", output_asset_ids=("a1_r256",), created_at=NOW)
    with pytest.raises(ValidationError):
        TransformRun(id="tr_1", parent_asset_ids=(), parameters={}, code_hash="abc",
                     output_asset_ids=("o",), created_at=NOW)
    DatasetVersion(id="ds_v1", manifest_uri="manifests/ds_v1.json", manifest_sha256=SHA,
                   license_summary=("CC-BY-NC-SA-4.0",))
    with pytest.raises(ValidationError):
        DatasetVersion(id="ds_v1", manifest_uri="m", manifest_sha256=SHA, license_summary=())


def test_annotation_keeps_source_label():
    assert _annotation(source_label="crack").source_label == "crack"
    assert _annotation().source_label is None


def test_research_view_cannot_contain_final_test():
    from adapt_vision.domain.data import ResearchSplitView

    ok = _split([SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN)])
    ResearchSplitView(split=ok, full_split_sha256=SHA)
    bad = _split([SplitAssignment(asset_id="a2", group_id="g2", split=Split.FINAL_TEST)])
    with pytest.raises(ValidationError, match="final_test"):
        ResearchSplitView(split=bad, full_split_sha256=SHA)
