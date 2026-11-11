from datetime import UTC, datetime

import numpy as np
from PIL import Image

from adapt_vision.data.ingest_mvtec import ingest_mvtec
from adapt_vision.data.quality import laplacian_variance
from adapt_vision.data.validate import validate_index
from adapt_vision.domain.enums import Disposition, Severity
from adapt_vision.storage.events import EventLog
from adapt_vision.storage.metadata import MetadataStore
from tests.fixtures.synthetic import write_mask

AT = datetime(2026, 11, 10, tzinfo=UTC)


def _index(settings):
    with MetadataStore(settings.metadata_db) as store:
        events = EventLog(settings.events_path)
        return ingest_mvtec(settings, store, events, ["bottle", "metal_nut"],
                            archive_sha256="c" * 64, acquired_at=AT, trace_id="t").index


def _types(result, asset_id):
    return {i.issue_type for i in result.issues if i.asset_id == asset_id}


def test_clean_fixture_is_not_blocked(mvtec_settings):
    """AC-02: temiz veri yanlışlıkla bloklanmaz; maskesiz anomali yalnız uyarıdır."""
    idx = _index(mvtec_settings)
    result = validate_index(mvtec_settings.raw_dir, idx)
    assert result.quarantined == frozenset()
    crack_id = idx[idx.source_label == "crack"].asset_id.iloc[0]
    (issue,) = [i for i in result.issues if i.asset_id == crack_id]
    assert issue.issue_type == "mask_missing" and issue.severity is Severity.WARNING
    assert issue.disposition is Disposition.FLAGGED
    assert len(result.measurements) == len(idx)


def test_injected_faults_are_quarantined(mvtec_settings):
    root = mvtec_settings.raw_dir / "mvtec_ad" / "bottle"
    (root / "test" / "good" / "000.png").write_bytes(b"not an image")
    write_mask(root / "ground_truth" / "broken_large" / "000_mask.png", size=(5, 5))
    gray = np.full((10, 20), 128, dtype=np.uint8)
    Image.fromarray(gray, mode="L").save(root / "ground_truth" / "broken_large" / "001_mask.png")
    idx = _index(mvtec_settings)
    train_dir = root / "train" / "good"
    # alımdan sonra değiştirilmiş dosya
    (train_dir / "000.png").write_bytes((train_dir / "001.png").read_bytes())
    result = validate_index(mvtec_settings.raw_dir, idx)

    def asset(uri):
        return idx[idx.raw_uri == f"mvtec_ad/bottle/{uri}"].asset_id.iloc[0]

    assert "decode_error" in _types(result, asset("test/good/000.png"))
    assert "mask_dimension_mismatch" in _types(result, asset("test/broken_large/000.png"))
    assert "mask_not_binary" in _types(result, asset("test/broken_large/001.png"))
    assert "hash_mismatch" in _types(result, asset("train/good/000.png"))
    assert len(result.quarantined) == 4
    assert all(i.disposition is Disposition.QUARANTINED
               for i in result.issues if i.severity is Severity.CRITICAL)


def test_issue_ids_are_deterministic(mvtec_settings):
    idx = _index(mvtec_settings)
    a = validate_index(mvtec_settings.raw_dir, idx)
    b = validate_index(mvtec_settings.raw_dir, idx)
    assert [i.id for i in a.issues] == [i.id for i in b.issues]


def test_laplacian_variance_tracks_sharpness():
    flat = np.full((32, 32), 100, dtype=np.uint8)
    checker = (np.indices((32, 32)).sum(axis=0) % 2 * 255).astype(np.uint8)
    blurred = np.asarray(Image.fromarray(checker).resize((8, 8)).resize((32, 32)))
    assert laplacian_variance(flat) == 0.0
    assert laplacian_variance(checker) > laplacian_variance(blurred) > 0.0
