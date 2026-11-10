"""İçerik hash'leme yardımcıları (needs §6.2, NFR-01)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

_CHUNK_BYTES = 1 << 20
_ID_SEPARATOR = "\x1f"  # parça sınırlarını belirsizleştirmemek için ayırıcı


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_json(obj: Any) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_json(obj: Any) -> str:
    return sha256_bytes(canonical_json(obj))


def content_id(prefix: str, *parts: str) -> str:
    if not prefix.isidentifier():
        raise ValueError(f"geçersiz kimlik öneki: {prefix!r}")
    digest = sha256_bytes(_ID_SEPARATOR.join(parts).encode("utf-8"))
    return f"{prefix}_{digest[:16]}"
