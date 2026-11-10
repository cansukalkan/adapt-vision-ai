"""Colab araştırma paketi: final test içermeyen, hash doğrulamalı zip (ADR-003, needs §19.2)."""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import pandas as pd

from adapt_vision.config import Settings
from adapt_vision.data.pipeline import research_index_path, research_version_id
from adapt_vision.data.split_lock import research_split_path
from adapt_vision.domain.data import ResearchSplitView
from adapt_vision.domain.errors import ArtifactMismatch
from adapt_vision.storage.manifest import Manifest, read_manifest, verify_manifest_files
from adapt_vision.storage.metadata import MetadataStore


@dataclass(frozen=True)
class BundleContents:
    root: Path  # raw/ dizini: manifest yolları buna görelidir
    view: ResearchSplitView
    index: pd.DataFrame
    manifest: Manifest


def build_research_bundle(settings: Settings, split_id: str) -> Path:
    with MetadataStore(settings.metadata_db) as store:
        version = store.get_dataset_version(research_version_id(split_id))
    if version is None:
        raise FileNotFoundError(f"önce `adapt prepare` çalıştırın: {split_id}")
    manifest_path = settings.data_root / version.manifest_uri
    manifest = read_manifest(manifest_path, expected_sha256=version.manifest_sha256)
    problems = verify_manifest_files(manifest, settings.raw_dir)
    if problems:
        raise ArtifactMismatch("ham dosyalar manifestle uyuşmuyor", {"problems": problems[:20]})
    out = settings.data_root / "bundles" / f"research_{split_id}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".zip.tmp")
    meta = {"split_id": split_id, "dataset_version": version.model_dump(mode="json")}
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("bundle.json", json.dumps(meta, indent=2, sort_keys=True))
        zf.write(research_split_path(settings, split_id), "research_split.json")
        zf.write(research_index_path(settings, split_id), "research_index.parquet")
        zf.write(manifest_path, "manifest.json")
        for entry in manifest.entries:
            zf.write(settings.raw_dir / PurePosixPath(entry.path), f"raw/{entry.path}")
    tmp.replace(out)
    return out


def extract_bundle(zip_path: Path, dest: Path) -> BundleContents:
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest)
    return open_bundle(dest)


def open_bundle(dest: Path) -> BundleContents:
    """Açılmış paketi her kullanımda yeniden doğrular (manifest + dosya hash'leri)."""
    meta = json.loads((dest / "bundle.json").read_text(encoding="utf-8"))
    manifest = read_manifest(dest / "manifest.json",
                             expected_sha256=meta["dataset_version"]["manifest_sha256"])
    problems = verify_manifest_files(manifest, dest / "raw")
    if problems:
        raise ArtifactMismatch("paket bütünlüğü bozuk", {"problems": problems[:20]})
    view = ResearchSplitView.model_validate_json((dest / "research_split.json").read_bytes())
    index = pd.read_parquet(dest / "research_index.parquet")
    return BundleContents(dest / "raw", view, index, manifest)
