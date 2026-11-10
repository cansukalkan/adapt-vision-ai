from datetime import UTC, datetime

import pytest

from adapt_vision.data.ingest_mvtec import LICENSE_ID, ingest_mvtec, read_license_id
from adapt_vision.domain.enums import DefectLabel, TopLabel
from adapt_vision.storage.events import EventLog
from adapt_vision.storage.metadata import MetadataStore

AT = datetime(2026, 11, 10, 12, 38, tzinfo=UTC)
ARCHIVE = "c" * 64


def _ingest(settings, store, categories=("bottle", "metal_nut")):
    return ingest_mvtec(settings, store, EventLog(settings.events_path), list(categories),
                        archive_sha256=ARCHIVE, acquired_at=AT, trace_id="trace_test")


def test_ingest_registers_images_masks_and_annotations(mvtec_settings):
    with MetadataStore(mvtec_settings.metadata_db) as store:
        result = _ingest(mvtec_settings, store)
        idx = result.index
        assert len(idx) == 12 and idx["registered"].all()
        assert idx["mask_asset_id"].notna().sum() == 3
        assert result.n_new_assets == 15  # 12 görüntü + 3 maske
        crack = idx[(idx.category == "bottle") & (idx.source_label == "crack")].iloc[0]
        ann = store.annotations_for(crack.asset_id)[0]
        assert ann.top_label is TopLabel.ANOMALY and ann.defect_label is DefectLabel.CRACK
        assert ann.mask_available is False and ann.source_label == "crack"
        good = idx[idx.source_label == "good"].iloc[0]
        good_ann = store.annotations_for(good.asset_id)[0]
        assert good_ann.top_label is TopLabel.NORMAL and good_ann.defect_label is None
        assert store.get_source("mvtec_ad").license_id == LICENSE_ID
        assert result.raw_manifest_path.is_file()


def test_ingest_is_idempotent(mvtec_settings):
    with MetadataStore(mvtec_settings.metadata_db) as store:
        first = _ingest(mvtec_settings, store)
        second = _ingest(mvtec_settings, store)
    assert second.n_new_assets == 0
    assert second.raw_manifest_sha256 == first.raw_manifest_sha256
    assert list(second.index["asset_id"]) == list(first.index["asset_id"])
    events = EventLog(mvtec_settings.events_path).read_all()
    assert [e.event_type for e in events] == ["data.ingested", "data.ingested"]


def test_undecodable_file_is_indexed_but_not_registered(mvtec_settings):
    bad = mvtec_settings.raw_dir / "mvtec_ad" / "bottle" / "test" / "good" / "000.png"
    bad.write_bytes(b"not an image")
    with MetadataStore(mvtec_settings.metadata_db) as store:
        idx = _ingest(mvtec_settings, store).index
        row = idx[idx.raw_uri == "mvtec_ad/bottle/test/good/000.png"].iloc[0]
        assert not row.registered and store.get_asset(row.asset_id) is None


def test_license_must_be_present_and_expected(mvtec_settings):
    root = mvtec_settings.raw_dir / "mvtec_ad"
    assert read_license_id(root) == LICENSE_ID
    (root / "license.txt").write_text("MIT License\n", encoding="utf-8")
    with pytest.raises(ValueError, match="lisans"):
        read_license_id(root)
    (root / "license.txt").unlink()
    with pytest.raises(FileNotFoundError):
        read_license_id(root)


def test_unknown_category_is_rejected(mvtec_settings):
    with MetadataStore(mvtec_settings.metadata_db) as store, pytest.raises(FileNotFoundError):
        _ingest(mvtec_settings, store, categories=("does_not_exist",))
