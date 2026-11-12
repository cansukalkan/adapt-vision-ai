"""Atomik ve idempotent dosya yazımı (needs §6.1 'Yayın', §6.2 idempotency)."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.hashing import sha256_bytes, sha256_file


def json_bytes(payload: Any) -> bytes:
    text = json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
    return (text + "\n").encode("utf-8")


def write_bytes_atomic(path: Path, data: bytes) -> str:
    """Aynı içerik no-op; farklı içerik çakışmadır; kısmi dosya asla görünmez."""
    digest = sha256_bytes(data)
    if path.exists():
        existing = sha256_file(path)
        if existing == digest:
            return digest
        raise IdempotencyConflict(
            f"{path.name} farklı içerikle zaten yayımlanmış",
            {"path": str(path), "existing_sha256": existing, "new_sha256": digest},
        )
    _replace(path, data)
    return digest


def replace_bytes_atomic(path: Path, data: bytes) -> str:
    """Türev çıktıyı atomik olarak yeniden yazar (yayın değildir; kısmi dosya görünmez)."""
    _replace(path, data)
    return sha256_bytes(data)


def _replace(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
