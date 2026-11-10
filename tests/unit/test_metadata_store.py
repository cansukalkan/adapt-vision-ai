import sqlite3
from datetime import UTC, datetime

import pytest

from adapt_vision.domain.data import Asset, Source
from adapt_vision.domain.enums import AssetType
from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.metadata import MetadataStore

NOW = datetime(2026, 11, 10, tzinfo=UTC)
SRC = Source(id="mvtec_ad", uri="https://example.org", acquisition_time=NOW,
             license_id="CC-BY-NC-SA-4.0", access_scope="public", source_version="1.0")


def _asset(asset_id="img_1", sha="1" * 64, source_id="mvtec_ad"):
    return Asset(id=asset_id, source_id=source_id, raw_uri=f"raw/{asset_id}.png", sha256=sha,
                 mime="image/png", width=8, height=8, group_id="g1", asset_type=AssetType.IMAGE)


@pytest.fixture
def store(tmp_path):
    with MetadataStore(tmp_path / "meta.sqlite") as s:
        yield s


def test_put_is_idempotent(store):
    assert store.put_source(SRC) is True
    assert store.put_source(SRC) is False
    assert store.get_source("mvtec_ad") == SRC
    assert store.get_source("nope") is None


def test_conflicting_payload_for_same_id_is_rejected(store):
    store.put_source(SRC)
    changed = SRC.model_copy(update={"license_id": "other"})
    with pytest.raises(IdempotencyConflict):
        store.put_source(changed)


def test_assets_require_existing_source_and_are_queryable_by_hash(store):
    with pytest.raises(sqlite3.IntegrityError):
        store.put_asset(_asset(source_id="unknown_src"))
    store.put_source(SRC)
    a1, a2 = _asset("img_1"), _asset("img_2")
    assert store.put_asset(a1) and store.put_asset(a2)
    assert store.get_asset("img_1") == a1
    assert [a.id for a in store.assets_with_sha256("1" * 64)] == ["img_1", "img_2"]


def test_data_persists_across_connections(tmp_path):
    db = tmp_path / "meta.sqlite"
    with MetadataStore(db) as s:
        s.put_source(SRC)
    with MetadataStore(db) as s:
        assert s.get_source("mvtec_ad") == SRC


def _ann(asset_id="img_1"):
    from adapt_vision.domain.data import Annotation
    from adapt_vision.domain.enums import AnnotationStatus, TopLabel

    return Annotation(id=f"ann_{asset_id}", asset_id=asset_id, top_label=TopLabel.NORMAL,
                      mask_available=False, annotator="mvtec", guideline_version="g",
                      status=AnnotationStatus.VERIFIED, label_source="dataset_official",
                      created_at=NOW)


def test_annotations_quality_issues_and_dataset_versions(store):
    from adapt_vision.domain.data import DatasetVersion, QualityIssue
    from adapt_vision.domain.enums import Disposition, Severity

    store.put_source(SRC)
    store.put_asset(_asset("img_1"))
    assert store.put_annotation(_ann()) is True
    assert store.annotations_for("img_1") == [_ann()]
    qi = QualityIssue(id="qi_1", asset_id="img_1", check_version="v1", issue_type="decode_error",
                      severity=Severity.CRITICAL, disposition=Disposition.QUARANTINED)
    store.put_quality_issue(qi)
    assert store.quality_issues() == [qi] and store.quality_issues("other") == []
    dv = DatasetVersion(id="ds_1", manifest_uri="manifests/ds_1.json", manifest_sha256="2" * 64,
                        license_summary=("CC-BY-NC-SA-4.0",))
    store.put_dataset_version(dv)
    assert store.get_dataset_version("ds_1") == dv
    assert [a.id for a in store.all_assets()] == ["img_1"]


def test_transaction_rolls_back_on_error(store):
    with pytest.raises(RuntimeError):
        with store.transaction():
            store.put_source(SRC)
            raise RuntimeError("boom")
    assert store.get_source("mvtec_ad") is None
    with store.transaction():
        store.put_source(SRC)
        store.put_asset(_asset("img_1"))
    assert store.get_asset("img_1") is not None
