import pytest

from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.atomic import json_bytes, write_bytes_atomic
from adapt_vision.storage.hashing import sha256_bytes


def test_write_bytes_atomic_is_idempotent_and_conflict_safe(tmp_path):
    out = tmp_path / "a" / "x.json"
    digest = write_bytes_atomic(out, b"one")
    assert digest == sha256_bytes(b"one") and out.read_bytes() == b"one"
    assert write_bytes_atomic(out, b"one") == digest
    with pytest.raises(IdempotencyConflict):
        write_bytes_atomic(out, b"two")
    assert list(out.parent.glob("*.tmp")) == []


def test_json_bytes_is_canonical_and_newline_terminated():
    assert json_bytes({"b": 1, "a": "ç"}) == '{\n  "a": "ç",\n  "b": 1\n}\n'.encode()
