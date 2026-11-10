"""Atomik, hash doğrulamalı manifestler (needs §6.1 'Yayın', §6.2)."""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

from pydantic import Field, NonNegativeInt, field_validator, model_validator

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.errors import ArtifactMismatch, IdempotencyConflict
from adapt_vision.storage.hashing import sha256_bytes, sha256_file


class ManifestEntry(DomainModel):
    path: str
    sha256: Sha256
    size_bytes: NonNegativeInt

    @field_validator("path")
    @classmethod
    def _relative_posix(cls, value: str) -> str:
        p = PurePosixPath(value)
        if (
            value in ("", ".")
            or "\\" in value
            or ":" in value
            or p.is_absolute()
            or ".." in p.parts
        ):
            raise ValueError(f"manifest yolu göreli POSIX olmalı: {value!r}")
        return value


class Manifest(DomainModel):
    manifest_id: Identifier
    created_at: UtcDatetime
    entries: tuple[ManifestEntry, ...]
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _unique_paths(self) -> Manifest:
        paths = [e.path for e in self.entries]
        if len(paths) != len(set(paths)):
            raise ValueError("manifestte yinelenen yol var")
        return self


def build_manifest(
    manifest_id: str,
    root: Path,
    relative_paths: Iterable[str],
    metadata: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> Manifest:
    entries = []
    for rel in sorted(set(relative_paths)):
        file = root / PurePosixPath(rel)
        entries.append(
            ManifestEntry(path=rel, sha256=sha256_file(file), size_bytes=file.stat().st_size)
        )
    return Manifest(
        manifest_id=manifest_id,
        created_at=now or datetime.now(UTC),
        entries=tuple(entries),
        metadata=dict(metadata or {}),
    )


def manifest_bytes(manifest: Manifest) -> bytes:
    payload = manifest.model_dump(mode="json")
    text = json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False)
    return (text + "\n").encode("utf-8")


def write_manifest_atomic(manifest: Manifest, path: Path) -> str:
    """Manifesti atomik yazar; aynı içerik no-op, farklı içerik çakışmadır."""
    data = manifest_bytes(manifest)
    digest = sha256_bytes(data)
    if path.exists():
        existing = sha256_file(path)
        if existing == digest:
            return digest
        raise IdempotencyConflict(
            f"{path.name} farklı içerikle zaten yayımlanmış",
            {"path": str(path), "existing_sha256": existing, "new_sha256": digest},
        )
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
    return digest


def read_manifest(path: Path, expected_sha256: str | None = None) -> Manifest:
    data = path.read_bytes()
    actual = sha256_bytes(data)
    if expected_sha256 is not None and actual != expected_sha256:
        raise ArtifactMismatch(
            f"{path.name} hash'i beklenenle uyuşmuyor",
            {"path": str(path), "expected": expected_sha256, "actual": actual},
        )
    return Manifest.model_validate_json(data)


def verify_manifest_files(manifest: Manifest, root: Path) -> list[str]:
    """Manifest hash'i yetmez; referans verilen dosyaların kendisi de doğrulanır (§6.2)."""
    problems = []
    for entry in manifest.entries:
        file = root / PurePosixPath(entry.path)
        if not file.is_file():
            problems.append(f"missing:{entry.path}")
        elif file.stat().st_size != entry.size_bytes or sha256_file(file) != entry.sha256:
            problems.append(f"mismatch:{entry.path}")
    return problems
