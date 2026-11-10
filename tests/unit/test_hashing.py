import pytest

from adapt_vision.storage.hashing import (
    canonical_json,
    content_id,
    sha256_bytes,
    sha256_file,
    sha256_json,
)

EMPTY_SHA = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ABC_SHA = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_sha256_known_vectors():
    assert sha256_bytes(b"") == EMPTY_SHA
    assert sha256_bytes(b"abc") == ABC_SHA


def test_sha256_file_matches_bytes(tmp_path):
    data = bytes(range(256)) * 5000  # birden fazla okuma parçası
    f = tmp_path / "x.bin"
    f.write_bytes(data)
    assert sha256_file(f) == sha256_bytes(data)


def test_canonical_json_is_order_independent_and_strict():
    assert canonical_json({"b": 1, "a": [1, 2]}) == canonical_json({"a": [1, 2], "b": 1})
    assert sha256_json({"b": 1, "a": 2}) == sha256_json({"a": 2, "b": 1})
    with pytest.raises(ValueError):
        canonical_json({"x": float("nan")})


def test_content_id_is_deterministic_and_unambiguous():
    assert content_id("asset", "src", "abc") == content_id("asset", "src", "abc")
    assert content_id("asset", "a", "bc") != content_id("asset", "ab", "c")
    cid = content_id("asset", "x")
    assert cid.startswith("asset_") and len(cid) == len("asset_") + 16
    with pytest.raises(ValueError):
        content_id("bad prefix", "x")
