"""Veri komutlarının iş mantığı (CLI bunları çağırır).

Her fonksiyon tek bir çıktı üretir ve tekrar çalıştırıldığında aynı sonucu
verir.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from adapt_vision.config import Settings
from adapt_vision.data.coverage import coverage_matrix, load_mapping, render_coverage_markdown
from adapt_vision.data.fixtures import (
    FIXTURE_CATEGORIES,
    GALLERY_CATEGORIES,
    GALLERY_EXTRA_CATEGORIES,
    GALLERY_EXTRA_SEED,
    GALLERY_EXTRA_TOPUP_SEED,
    GALLERY_SEED,
    FIXTURE_SEED,
    PREFERRED_DEFECTS,
    copy_fixtures,
    select_fixtures,
    select_gallery,
    top_up_gallery,
)
from adapt_vision.data.manifest import build_manifest, verify_manifest, write_manifest
from adapt_vision.data.mvtec import scan_mvtec
from adapt_vision.data.split import SPLIT_SEED, check_no_group_overlap, draft_split
from adapt_vision.files import write_json_atomic

MVTEC_SOURCE_ID = "mvtec_ad"
MVTEC_ARCHIVE_SHA256 = "cf4313b13603bec67abb49ca959488f7eedce2a9f7795ec54446c649ac98cd3d"
ATTRIBUTION = (
    "MVTec AD — Bergmann, Fauser, Sattlegger, Steger. A Comprehensive Real-World Dataset for "
    "Unsupervised Anomaly Detection. CVPR 2019. Lisans: CC BY-NC-SA 4.0 (MVTec Software GmbH)."
)
MVTEC_SOURCE: dict[str, Any] = {
    "id": MVTEC_SOURCE_ID,
    "name": "MVTec Anomaly Detection Dataset (MVTec AD)",
    "uri": "https://www.mvtec.com/research-teaching/datasets/mvtec-ad",
    "license_id": "CC-BY-NC-SA-4.0",
    "access_scope": "development",
    "source_version": f"archive-sha256:{MVTEC_ARCHIVE_SHA256}",
    "attribution": ATTRIBUTION,
}


class Paths:
    def __init__(self, settings: Settings):
        root = settings.project_root
        self.mvtec_raw = settings.raw_root / "mvtec_ad"
        self.raw_manifest = root / "manifests" / "mvtec_ad_raw.json"
        self.split_draft = root / "manifests" / "split_draft_v0.json"
        self.coverage_doc = root / "docs" / "data_coverage.md"
        self.fixtures_root = root / "demo" / "fixtures" / "mvtec_ad"
        self.fixtures_index = root / "demo" / "fixtures" / "fixtures.json"
        self.gallery_root = root / "demo" / "gallery" / "mvtec_ad"
        self.gallery_index = root / "demo" / "gallery" / "gallery.json"


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def make_manifest(settings: Settings) -> dict[str, Any]:
    paths = Paths(settings)
    manifest = build_manifest(paths.mvtec_raw, MVTEC_SOURCE_ID, MVTEC_ARCHIVE_SHA256)
    write_manifest(manifest, paths.raw_manifest)
    return manifest


def verify(settings: Settings):
    paths = Paths(settings)
    return verify_manifest(paths.mvtec_raw, _load_json(paths.raw_manifest))


def make_coverage(settings: Settings) -> Path:
    paths = Paths(settings)
    mapping = load_mapping()
    rows = coverage_matrix(scan_mvtec(paths.mvtec_raw), mapping)
    paths.coverage_doc.write_text(render_coverage_markdown(rows, mapping), encoding="utf-8")
    return paths.coverage_doc


def make_fixtures(settings: Settings) -> list[dict[str, Any]]:
    paths = Paths(settings)
    records = scan_mvtec(paths.mvtec_raw)
    chosen = select_fixtures(records, FIXTURE_CATEGORIES, FIXTURE_SEED, PREFERRED_DEFECTS)
    entries = copy_fixtures(chosen, paths.mvtec_raw, paths.fixtures_root)
    write_json_atomic(
        {
            "schema_version": "1.0",
            "source_id": MVTEC_SOURCE_ID,
            "attribution": ATTRIBUTION,
            "license": "CC BY-NC-SA 4.0",
            "seed": FIXTURE_SEED,
            "root": "demo/fixtures/mvtec_ad",
            "note": "Demo görüntüleri split'te her zaman dev_search'e gider; final teste girmez.",
            "fixtures": entries,
        },
        paths.fixtures_index,
    )
    return entries


def make_gallery(settings: Settings) -> list[dict[str, Any]]:
    """Arayüz için vaka galerisi (yalnız dev_search test görüntüleri; deneyleri etkilemez)."""
    from adapt_vision.data.split_lock import load_locked_split

    paths = Paths(settings)
    split = load_locked_split(settings.locked_split_file)
    fixture_sources = {f["source_path"] for f in _load_json(paths.fixtures_index)["fixtures"]}
    records = scan_mvtec(paths.mvtec_raw)
    chosen = select_gallery(records, split.by_path, GALLERY_CATEGORIES, GALLERY_SEED,
                            exclude=fixture_sources)
    chosen += select_gallery(records, split.by_path, GALLERY_EXTRA_CATEGORIES, GALLERY_EXTRA_SEED,
                             exclude=fixture_sources, good_per_category=1,
                             defect_types_per_category=1)
    chosen += top_up_gallery(records, split.by_path, GALLERY_EXTRA_CATEGORIES,
                             GALLERY_EXTRA_TOPUP_SEED, already=chosen, exclude=fixture_sources)
    leaked = [r.image_path for r in chosen if split.by_path[r.image_path]["split"] != "dev_search"]
    if leaked:
        raise RuntimeError(f"Galeriye dev_search dışı görüntü girdi: {leaked[:3]}")
    entries = copy_fixtures(chosen, paths.mvtec_raw, paths.gallery_root)
    write_json_atomic(
        {
            "schema_version": "1.0",
            "source_id": MVTEC_SOURCE_ID,
            "attribution": ATTRIBUTION,
            "license": "CC BY-NC-SA 4.0",
            "seed": GALLERY_SEED,
            "extra_seed": GALLERY_EXTRA_SEED,
            "extra_topup_seed": GALLERY_EXTRA_TOPUP_SEED,
            "root": "demo/gallery/mvtec_ad",
            "split_sha256": split.assignments_hash,
            "note": "Vaka galerisi: kilitli split'te dev_search olan resmî test görüntüleri. "
                    "Eğitim bankasında ve final testte yoktur; deney hariç tutma listesini "
                    "(fixtures.json) değiştirmez.",
            "fixtures": entries,
        },
        paths.gallery_index,
    )
    return entries


def make_split_draft(settings: Settings) -> dict[str, Any]:
    paths = Paths(settings)
    sha_by_path = {f["path"]: f["sha256"] for f in _load_json(paths.raw_manifest)["files"]}
    records = scan_mvtec(paths.mvtec_raw)
    forced = {f["source_path"] for f in _load_json(paths.fixtures_index)["fixtures"]}
    split = draft_split(records, sha_by_path, SPLIT_SEED, forced_dev=forced)
    overlap = check_no_group_overlap(split)
    if overlap:
        raise RuntimeError(f"Grup çakışması: {overlap[:5]}")
    write_json_atomic(split, paths.split_draft)
    return split
