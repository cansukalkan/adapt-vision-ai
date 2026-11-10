"""Değişmez DatasetVersion yayımı (FR-04, needs §6.1 'Yayın')."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from adapt_vision.config import Settings
from adapt_vision.domain.data import DatasetVersion
from adapt_vision.storage.manifest import build_manifest, write_manifest_atomic
from adapt_vision.storage.metadata import MetadataStore


def publish_dataset_version(
    settings: Settings,
    store: MetadataStore,
    *,
    version_id: str,
    root: Path,
    relative_paths: Iterable[str],
    license_summary: Sequence[str],
    now: datetime,
    parent_version: str | None = None,
    transform_ids: Sequence[str] = (),
    metadata: Mapping[str, Any] | None = None,
) -> DatasetVersion:
    manifest = build_manifest(version_id, root, relative_paths, metadata, now=now)
    path = settings.manifests_dir / f"{version_id}.json"
    sha = write_manifest_atomic(manifest, path)
    version = DatasetVersion(
        id=version_id, manifest_uri=path.relative_to(settings.data_root).as_posix(),
        manifest_sha256=sha, parent_version=parent_version, transform_ids=tuple(transform_ids),
        license_summary=tuple(license_summary),
    )
    store.put_dataset_version(version)
    return version
