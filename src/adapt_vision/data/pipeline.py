"""Uçtan uca veri hazırlığı: alım → doğrulama → tekrar → split → kilit → yayım (needs §6.1).

Raporlar ikiye ayrılır (needs §5.3, §19.2): tam raporlar `ADAPT_FINAL_ROOT/reports/` altına,
final test kimlikleri çıkarılmış raporlar `ADAPT_DATA_ROOT/reports/` altına yazılır.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from adapt_vision.config import Settings
from adapt_vision.data.dedup import DuplicateResult, find_duplicates
from adapt_vision.data.ingest_mvtec import LICENSE_ID, ingest_mvtec
from adapt_vision.data.publish import publish_dataset_version
from adapt_vision.data.split import DEFAULT_RATIOS, build_split
from adapt_vision.data.split_lock import LockedSplit, lock_split
from adapt_vision.data.validate import ValidationResult, validate_index
from adapt_vision.domain.data import DatasetVersion
from adapt_vision.domain.enums import Split
from adapt_vision.storage.events import EventLog, make_event
from adapt_vision.storage.metadata import MetadataStore


@dataclass(frozen=True)
class PrepareConfig:
    categories: tuple[str, ...]
    archive_sha256: str
    acquired_at: datetime
    seed: int
    max_distance: int | Mapping[str, int]
    split_id: str
    ratios: Mapping[Split, float] = field(default_factory=lambda: dict(DEFAULT_RATIOS))


@dataclass(frozen=True)
class PrepareSummary:
    raw_version: DatasetVersion
    research_version: DatasetVersion
    locked: LockedSplit
    n_images: int
    n_quarantined: int
    n_flagged: int
    n_excluded: int
    n_multi_groups: int
    split_counts: dict[str, int]
    report_dir: Path


def _threshold_record(max_distance: int | Mapping[str, int]) -> int | dict[str, int]:
    return dict(sorted(max_distance.items())) if isinstance(max_distance, Mapping) else max_distance


def research_version_id(split_id: str) -> str:
    return f"ds_research_{split_id}"


def research_index_path(settings: Settings, split_id: str) -> Path:
    return settings.data_root / "indexes" / f"research_{split_id}.parquet"


def _write_reports(
    out_dir: Path,
    val: ValidationResult,
    dup: DuplicateResult,
    split_summary: pd.DataFrame,
    *,
    hidden: Collection[str],
) -> pd.DataFrame:
    """`hidden` kimliklerini içeren satırları çıkararak raporları yazar; nn özetini döndürür."""
    out_dir.mkdir(parents=True, exist_ok=True)
    hide = set(hidden)
    issues = pd.DataFrame([i.model_dump(mode="json") for i in val.issues],
                          columns=["id", "asset_id", "check_version", "issue_type", "severity",
                                   "measurement", "disposition", "schema_version"])
    groups = dup.groups[~dup.groups.asset_id.isin(hide)]
    pairs = dup.pairs[~dup.pairs.asset_a.isin(hide) & ~dup.pairs.asset_b.isin(hide)]
    val.measurements[~val.measurements.asset_id.isin(hide)].to_parquet(
        out_dir / "quality_measurements.parquet", index=False)
    issues[~issues.asset_id.isin(hide)].to_csv(out_dir / "quality_issues.csv", index=False)
    groups.to_parquet(out_dir / "dedup_groups.parquet", index=False)
    pairs.to_csv(out_dir / "dedup_pairs.csv", index=False)
    split_summary.to_csv(out_dir / "split_summary.csv", index=False)
    return groups.groupby("category").nn_distance.describe(percentiles=[0.01, 0.05, 0.5])


def prepare_mvtec(
    settings: Settings, config: PrepareConfig, *, trace_id: str, now: datetime
) -> PrepareSummary:
    events = EventLog(settings.events_path)
    with MetadataStore(settings.metadata_db) as store:
        ing = ingest_mvtec(settings, store, events, list(config.categories),
                           archive_sha256=config.archive_sha256, acquired_at=config.acquired_at,
                           trace_id=trace_id)
        raw_version = DatasetVersion(
            id=ing.raw_manifest_id,
            manifest_uri=ing.raw_manifest_path.relative_to(settings.data_root).as_posix(),
            manifest_sha256=ing.raw_manifest_sha256, license_summary=(LICENSE_ID,),
        )
        store.put_dataset_version(raw_version)

        val = validate_index(settings.raw_dir, ing.index)
        with store.transaction():
            for issue in val.issues:
                store.put_quality_issue(issue)
        events.append(make_event("data.validated", trace_id, ing.raw_manifest_id, attributes={
            "n_quarantined": len(val.quarantined), "n_flagged": len(val.flagged)}))

        dup = find_duplicates(settings.raw_dir, ing.index, max_distance=config.max_distance,
                              exclude=val.quarantined)
        thresholds = _threshold_record(config.max_distance)
        events.append(make_event("data.deduplicated", trace_id, ing.raw_manifest_id, attributes={
            "max_distance": json.dumps(thresholds, sort_keys=True), "n_pairs": len(dup.pairs)}))

        res = build_split(ing.index, dup.groups, split_id=config.split_id,
                          dataset_version_id=raw_version.id, seed=config.seed,
                          rules={"dedup": "dhash16", "dedup_max_distance": thresholds},
                          now=now, quarantined=val.quarantined, ratios=config.ratios)
        locked = lock_split(res.split, settings)
        events.append(make_event("data.split_locked", trace_id, config.split_id,
                                 attributes={"view_sha256": locked.view_sha256}))

        research_ids = {a.asset_id for a in locked.view.split.assignments}
        research_rows = ing.index[ing.index.asset_id.isin(research_ids)]
        paths = research_rows.raw_uri.tolist() + research_rows.mask_uri.dropna().tolist()
        research_version = publish_dataset_version(
            settings, store, version_id=research_version_id(config.split_id),
            root=settings.raw_dir, relative_paths=paths, license_summary=(LICENSE_ID,), now=now,
            parent_version=raw_version.id,
            metadata={"root": "raw", "split_id": config.split_id,
                      "research_split_sha256": locked.view_sha256,
                      "categories": sorted(config.categories)},
        )
        events.append(make_event("data.dataset_published", trace_id, research_version.id))

    split_lookup = {a.asset_id: a.split.value for a in locked.view.split.assignments}
    research_index = research_rows.assign(split=research_rows.asset_id.map(split_lookup))
    index_path = research_index_path(settings, config.split_id)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    research_index.to_parquet(index_path, index=False)

    final_ids = set(res.split.assets_in(Split.FINAL_TEST))
    research_summary = res.summary[res.summary.split != Split.FINAL_TEST.value]
    _write_reports(locked_final_reports(settings, config.split_id), val, dup, res.summary,
                   hidden=())
    report_dir = settings.data_root / "reports" / config.split_id
    nn = _write_reports(report_dir, val, dup, research_summary, hidden=final_ids)

    n_multi = int(dup.groups.drop_duplicates("dup_group_id").group_size.gt(1).sum())
    counts = {s.value: len(res.split.assets_in(s)) for s in Split}
    lines = [
        f"# Veri hazırlık raporu — {config.split_id}", "",
        f"- Ham sürüm: `{raw_version.id}` (`{raw_version.manifest_sha256}`)",
        f"- Araştırma sürümü: `{research_version.id}` (`{research_version.manifest_sha256}`)",
        f"- Araştırma split görünümü SHA-256: `{locked.view_sha256}`",
        f"- Görüntü: {len(ing.index)} · karantina: {len(val.quarantined)} · "
        f"uyarı: {len(val.flagged)} · dışlanan: {len(res.excluded)} · "
        f"çoklu tekrar grubu: {n_multi}",
        f"- Bölme sayıları: {counts}", "",
        "## En yakın komşu dHash mesafesi (final test hariç, kategori bazında)", "",
        nn.to_markdown(), "",
        "## Araştırma bölmeleri (final_test hariç)", "",
        research_summary.to_markdown(index=False),
    ]
    (report_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                            newline="\n")
    return PrepareSummary(raw_version, research_version, locked, len(ing.index),
                          len(val.quarantined), len(val.flagged), len(res.excluded), n_multi,
                          counts, report_dir)


def locked_final_reports(settings: Settings, split_id: str) -> Path:
    """Tam (final dahil) raporlar yalnız final kökünde tutulur."""
    if settings.final_root is None:
        raise ValueError("ADAPT_FINAL_ROOT gerekli")
    return settings.final_root / "reports" / split_id
