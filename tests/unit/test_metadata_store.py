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
