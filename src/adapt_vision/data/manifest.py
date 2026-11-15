"""Ham veri manifesti: her dosyanın yolu, boyutu ve SHA-256 özeti.

Manifest git'e girer, veri girmez. ``verify_manifest`` klasörün manifestle
birebir aynı olup olmadığını söyler (eksik, fazla veya değişmiş dosya).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from adapt_vision.files import sha256_file, write_json_atomic

MANIFEST_SCHEMA_VERSION = "1.0"


def _iter_files(root: Path) -> list[Path]:
    return sorted((p for p in root.rglob("*") if p.is_file()), key=lambda p: p.as_posix())


def build_manifest(root: Path, source_id: str, archive_sha256: str | None) -> dict[str, Any]:
    files = []
    total = 0
    for path in _iter_files(root):
        size = path.stat().st_size
        total += size
        files.append(
            {
                "path": path.relative_to(root).as_posix(),
                "size": size,
                "sha256": sha256_file(path),
            }
        )
    files.sort(key=lambda f: f["path"])
    return {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "source_id": source_id,
        "archive_sha256": archive_sha256,
        "file_count": len(files),
        "total_bytes": total,
        "files": files,
    }


def write_manifest(manifest: dict[str, Any], out: Path) -> None:
    write_json_atomic(manifest, out)


@dataclass
class VerifyReport:
    missing: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not (self.missing or self.extra or self.changed)


def verify_manifest(root: Path, manifest: dict[str, Any]) -> VerifyReport:
    expected = {f["path"]: f for f in manifest["files"]}
    actual = {p.relative_to(root).as_posix(): p for p in _iter_files(root)}
    report = VerifyReport()
    report.missing = sorted(set(expected) - set(actual))
    report.extra = sorted(set(actual) - set(expected))
    for rel in sorted(set(expected) & set(actual)):
        entry = expected[rel]
        path = actual[rel]
        if path.stat().st_size != entry["size"] or sha256_file(path) != entry["sha256"]:
            report.changed.append(rel)
    return report
