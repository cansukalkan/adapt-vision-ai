from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.domain.errors import ArtifactMismatch, IdempotencyConflict
from adapt_vision.storage.hashing import sha256_bytes
from adapt_vision.storage.manifest import (
    Manifest,
    ManifestEntry,
    build_manifest,
    manifest_bytes,
    read_manifest,
    verify_manifest_files,
    write_manifest_atomic,
)

NOW = datetime(2026, 11, 10, tzinfo=UTC)


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "root"
    (root / "a").mkdir(parents=True)
    (root / "a" / "1.png").write_bytes(b"one")
    (root / "2.png").write_bytes(b"two")
    return root


def test_build_manifest_hashes_sorted_entries(tree):
    m = build_manifest("ds_v1", tree, ["2.png", "a/1.png", "2.png"], {"k": "v"}, now=NOW)
    assert [e.path for e in m.entries] == ["2.png", "a/1.png"]
    assert m.entries[1].sha256 == sha256_bytes(b"one")
    assert m.entries[1].size_bytes == 3


@pytest.mark.parametrize("bad", ["/abs.png", "../up.png", "a\\b.png", "C:/x.png", "", "."])
def test_entry_path_must_be_relative_posix(bad):
    with pytest.raises(ValidationError):
        ManifestEntry(path=bad, sha256="0" * 64, size_bytes=0)


def test_manifest_rejects_duplicate_paths():
    entry = ManifestEntry(path="a.png", sha256="0" * 64, size_bytes=1)
    with pytest.raises(ValidationError, match="yinelenen"):
        Manifest(manifest_id="ds_v1", created_at=NOW, entries=(entry, entry))


def test_write_is_atomic_idempotent_and_conflict_safe(tree, tmp_path):
    m = build_manifest("ds_v1", tree, ["2.png"], now=NOW)
    out = tmp_path / "manifests" / "ds_v1.json"
    digest = write_manifest_atomic(m, out)
    assert digest == sha256_bytes(out.read_bytes()) == sha256_bytes(manifest_bytes(m))
    assert write_manifest_atomic(m, out) == digest  # aynı içerik: no-op
    assert list(out.parent.glob("*.tmp")) == []
    other = build_manifest("ds_v1", tree, ["a/1.png"], now=NOW)
    with pytest.raises(IdempotencyConflict):
        write_manifest_atomic(other, out)


def test_read_verifies_expected_hash(tree, tmp_path):
    m = build_manifest("ds_v1", tree, ["2.png"], now=NOW)
    out = tmp_path / "m.json"
    digest = write_manifest_atomic(m, out)
    assert read_manifest(out, expected_sha256=digest) == m
    with pytest.raises(ArtifactMismatch):
        read_manifest(out, expected_sha256="f" * 64)


def test_verify_detects_missing_and_modified_files(tree):
    m = build_manifest("ds_v1", tree, ["2.png", "a/1.png"], now=NOW)
    assert verify_manifest_files(m, tree) == []
    (tree / "2.png").write_bytes(b"TWO")  # aynı boyut, farklı içerik
    (tree / "a" / "1.png").unlink()
    assert verify_manifest_files(m, tree) == ["mismatch:2.png", "missing:a/1.png"]
