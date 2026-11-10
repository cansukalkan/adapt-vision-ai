"""MVTec AD alımı (FR-01, needs §6.1 'Alım').

Ham dosyalar yerinde okunur; kopyalanmaz, taşınmaz, değiştirilmez. Kaynağın parça veya
çekim oturumu kimliği olmadığından her görüntü tekil bir kaynak grubuna (`src_<asset_id>`)
atanır; gerçek gruplama tekrar tespitinde (data/dedup.py) yapılır.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import get_args

import pandas as pd
from PIL import Image

from adapt_vision.config import Settings
from adapt_vision.data.mvtec_scan import suggest_ontology
from adapt_vision.domain.data import Annotation, Asset, ImageMime, Source
from adapt_vision.domain.enums import AnnotationStatus, AssetType, TopLabel
from adapt_vision.storage.events import EventLog, make_event
from adapt_vision.storage.hashing import content_id, sha256_file
from adapt_vision.storage.manifest import build_manifest, write_manifest_atomic
from adapt_vision.storage.metadata import MetadataStore

SOURCE_ID = "mvtec_ad"
SOURCE_URI = "https://www.mvtec.com/company/research/datasets/mvtec-ad"
LICENSE_FIRST_LINE = "Attribution-NonCommercial-ShareAlike 4.0 International"
LICENSE_ID = "CC-BY-NC-SA-4.0"
GUIDELINE_VERSION = "mvtec_ad_official"
ALLOWED_MIME = frozenset(get_args(ImageMime))
INDEX_COLUMNS = [
    "asset_id", "category", "source_split", "source_label", "top_label", "raw_uri", "sha256",
    "width", "height", "mime", "registered", "mask_asset_id", "mask_uri", "mask_sha256",
]


@dataclass(frozen=True)
class IngestResult:
    source: Source
    index: pd.DataFrame
    raw_manifest_id: str
    raw_manifest_path: Path
    raw_manifest_sha256: str
    n_new_assets: int


def read_license_id(mvtec_root: Path) -> str:
    """Kaynağı/lisansı bilinmeyen veri alınmaz (needs §6.1)."""
    license_file = mvtec_root / "license.txt"
    if not license_file.is_file():
        raise FileNotFoundError(f"{license_file} yok; lisansı bilinmeyen veri alınmaz")
    lines = license_file.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    first = lines[0].strip() if lines else ""
    if first != LICENSE_FIRST_LINE:
        raise ValueError(f"beklenmeyen lisans metni: {first!r}")
    return LICENSE_ID


def _image_info(path: Path) -> tuple[int, int, str] | None:
    try:
        with Image.open(path) as img:
            mime = Image.MIME.get(img.format or "")
            if mime not in ALLOWED_MIME:
                return None
            return img.width, img.height, mime
    except (OSError, SyntaxError, ValueError):
        return None


def _iter_images(cat_dir: Path) -> Iterator[tuple[str, str, Path]]:
    for source_split in ("train", "test"):
        split_dir = cat_dir / source_split
        if not split_dir.is_dir():
            continue
        for label_dir in sorted(p for p in split_dir.iterdir() if p.is_dir()):
            for img in sorted(p for p in label_dir.iterdir() if p.suffix.lower() == ".png"):
                yield source_split, label_dir.name, img


def ingest_mvtec(
    settings: Settings,
    store: MetadataStore,
    events: EventLog,
    categories: Sequence[str],
    *,
    archive_sha256: str,
    acquired_at: datetime,
    trace_id: str,
    mvtec_dirname: str = "mvtec_ad",
) -> IngestResult:
    raw_dir = settings.raw_dir
    mvtec_root = raw_dir / mvtec_dirname
    license_id = read_license_id(mvtec_root)
    categories = sorted(categories)
    for category in categories:
        if not (mvtec_root / category / "train").is_dir():
            raise FileNotFoundError(f"kategori bulunamadı: {mvtec_root / category}")

    source = Source(
        id=SOURCE_ID, uri=SOURCE_URI, acquisition_time=acquired_at, license_id=license_id,
        access_scope="public", source_version=f"archive_sha256:{archive_sha256}",
    )
    rows: list[dict[str, object]] = []
    manifest_paths: list[str] = []
    n_new = 0
    with store.transaction():
        store.put_source(source)
        for category in categories:
            cat_dir = mvtec_root / category
            for source_split, label, img in _iter_images(cat_dir):
                rel = img.relative_to(raw_dir).as_posix()
                asset_id = content_id("img", SOURCE_ID, rel)
                group_id = f"src_{asset_id}"
                sha = sha256_file(img)
                manifest_paths.append(rel)
                mask_path = cat_dir / "ground_truth" / label / f"{img.stem}_mask.png"
                has_mask = label != "good" and mask_path.is_file()
                mask_rel = mask_path.relative_to(raw_dir).as_posix() if has_mask else None
                mask_sha = sha256_file(mask_path) if has_mask else None
                mask_id = content_id("mask", SOURCE_ID, mask_rel) if mask_rel else None
                if mask_rel:
                    manifest_paths.append(mask_rel)
                info = _image_info(img)
                top_label = TopLabel.NORMAL if label == "good" else TopLabel.ANOMALY
                rows.append({
                    "asset_id": asset_id, "category": category, "source_split": source_split,
                    "source_label": label, "top_label": top_label.value, "raw_uri": rel,
                    "sha256": sha, "width": info[0] if info else None,
                    "height": info[1] if info else None, "mime": info[2] if info else None,
                    "registered": info is not None, "mask_asset_id": mask_id,
                    "mask_uri": mask_rel, "mask_sha256": mask_sha,
                })
                if info is None:
                    continue  # doğrulama 'decode_error' ile karantinaya alır
                width, height, mime = info
                n_new += store.put_asset(Asset(
                    id=asset_id, source_id=SOURCE_ID, raw_uri=rel, sha256=sha, mime=mime,
                    width=width, height=height, group_id=group_id, asset_type=AssetType.IMAGE,
                ))
                mask_info = _image_info(mask_path) if mask_rel else None
                if mask_rel and mask_info:
                    n_new += store.put_asset(Asset(
                        id=mask_id, source_id=SOURCE_ID, raw_uri=mask_rel, sha256=mask_sha,
                        mime=mask_info[2], width=mask_info[0], height=mask_info[1],
                        group_id=group_id, asset_type=AssetType.MASK,
                    ))
                store.put_annotation(Annotation(
                    id=content_id("ann", asset_id, GUIDELINE_VERSION), asset_id=asset_id,
                    top_label=top_label,
                    defect_label=None if label == "good" else suggest_ontology(label),
                    mask_available=has_mask, mask_uri=mask_rel, mask_sha256=mask_sha,
                    annotator="mvtec", guideline_version=GUIDELINE_VERSION,
                    status=AnnotationStatus.VERIFIED, label_source="dataset_official",
                    source_label=label, created_at=acquired_at,
                ))

    manifest_id = f"raw_{SOURCE_ID}_" + "-".join(categories)
    manifest = build_manifest(
        manifest_id, raw_dir, manifest_paths,
        {"source_id": SOURCE_ID, "categories": categories, "license_id": license_id},
        now=acquired_at,
    )
    manifest_path = settings.manifests_dir / f"{manifest_id}.json"
    manifest_sha = write_manifest_atomic(manifest, manifest_path)
    index = pd.DataFrame(rows, columns=INDEX_COLUMNS)
    events.append(make_event(
        "data.ingested", trace_id, manifest_id,
        payload_ref=manifest_path.relative_to(settings.data_root).as_posix(),
        attributes={"n_images": len(index), "n_masks": int(index["mask_uri"].notna().sum()),
                    "n_new_assets": n_new, "n_unregistered": int((~index["registered"]).sum())},
    ))
    return IngestResult(source, index, manifest_id, manifest_path, manifest_sha, n_new)
