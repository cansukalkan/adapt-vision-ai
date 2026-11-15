import hashlib
import json

from adapt_vision.data.manifest import build_manifest, verify_manifest, write_manifest


def _tree(tmp_path):
    root = tmp_path / "raw"
    (root / "a").mkdir(parents=True)
    (root / "a" / "x.png").write_bytes(b"xx")
    (root / "b.txt").write_bytes(b"merhaba")
    return root


def test_build_manifest_lists_sorted_relative_posix_paths_with_hashes(tmp_path):
    root = _tree(tmp_path)
    manifest = build_manifest(root, source_id="demo", archive_sha256="ab" * 32)
    assert manifest["source_id"] == "demo"
    assert manifest["file_count"] == 2
    assert manifest["total_bytes"] == 2 + 7
    assert [f["path"] for f in manifest["files"]] == ["a/x.png", "b.txt"]
    assert manifest["files"][0]["sha256"] == hashlib.sha256(b"xx").hexdigest()


def test_unchanged_tree_verifies_ok(tmp_path):
    root = _tree(tmp_path)
    report = verify_manifest(root, build_manifest(root, "demo", None))
    assert report.ok
    assert report.missing == report.extra == report.changed == []


def test_changed_missing_and_extra_files_are_reported(tmp_path):
    root = _tree(tmp_path)
    manifest = build_manifest(root, "demo", None)
    (root / "a" / "x.png").write_bytes(b"degisti")
    (root / "b.txt").unlink()
    (root / "yeni.bin").write_bytes(b"1")
    report = verify_manifest(root, manifest)
    assert not report.ok
    assert report.changed == ["a/x.png"]
    assert report.missing == ["b.txt"]
    assert report.extra == ["yeni.bin"]


def test_write_manifest_is_atomic_and_readable(tmp_path):
    root = _tree(tmp_path)
    out = tmp_path / "out" / "m.json"
    write_manifest(build_manifest(root, "demo", None), out)
    assert json.loads(out.read_text(encoding="utf-8"))["file_count"] == 2
    assert not list(out.parent.glob("*.tmp"))
