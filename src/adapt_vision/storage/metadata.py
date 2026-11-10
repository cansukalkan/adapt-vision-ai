"""SQLite metadata deposu (ADR-006). Görüntü baytları burada tutulmaz (needs §6.1)."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import TracebackType

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.data import (
    Annotation,
    Asset,
    DatasetVersion,
    QualityIssue,
    Source,
    TransformRun,
)
from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.hashing import canonical_json

# quality_issues.asset_id için yabancı anahtar yok: çözülemeyen dosyalar Asset olarak
# kaydedilmeden karantinaya alınır.
_SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(id),
    sha256 TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_assets_sha256 ON assets(sha256);
CREATE TABLE IF NOT EXISTS annotations (
    id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES assets(id),
    body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_annotations_asset ON annotations(asset_id);
CREATE TABLE IF NOT EXISTS quality_issues (
    id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_quality_asset ON quality_issues(asset_id);
CREATE TABLE IF NOT EXISTS transform_runs (id TEXT PRIMARY KEY, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dataset_versions (id TEXT PRIMARY KEY, body TEXT NOT NULL);
"""


class MetadataStore:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path)
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)
        self._tx_depth = 0

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> MetadataStore:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """İç içe çağrılabilir; en dıştaki blok commit/rollback yapar."""
        self._tx_depth += 1
        try:
            yield
        except BaseException:
            if self._tx_depth == 1:
                self._conn.rollback()
            raise
        else:
            if self._tx_depth == 1:
                self._conn.commit()
        finally:
            self._tx_depth -= 1

    def put_source(self, source: Source) -> bool:
        return self._put("sources", source.id, source, {})

    def get_source(self, source_id: str) -> Source | None:
        return self._get("sources", source_id, Source)

    def put_asset(self, asset: Asset) -> bool:
        return self._put(
            "assets", asset.id, asset, {"source_id": asset.source_id, "sha256": asset.sha256}
        )

    def get_asset(self, asset_id: str) -> Asset | None:
        return self._get("assets", asset_id, Asset)

    def all_assets(self) -> list[Asset]:
        return self._list("assets", Asset)

    def assets_with_sha256(self, sha256: str) -> list[Asset]:
        return self._list("assets", Asset, "sha256 = ?", (sha256,))

    def put_annotation(self, annotation: Annotation) -> bool:
        return self._put(
            "annotations", annotation.id, annotation, {"asset_id": annotation.asset_id}
        )

    def annotations_for(self, asset_id: str) -> list[Annotation]:
        return self._list("annotations", Annotation, "asset_id = ?", (asset_id,))

    def put_quality_issue(self, issue: QualityIssue) -> bool:
        return self._put("quality_issues", issue.id, issue, {"asset_id": issue.asset_id})

    def quality_issues(self, asset_id: str | None = None) -> list[QualityIssue]:
        if asset_id is None:
            return self._list("quality_issues", QualityIssue)
        return self._list("quality_issues", QualityIssue, "asset_id = ?", (asset_id,))

    def put_transform_run(self, run: TransformRun) -> bool:
        return self._put("transform_runs", run.id, run, {})

    def get_transform_run(self, run_id: str) -> TransformRun | None:
        return self._get("transform_runs", run_id, TransformRun)

    def put_dataset_version(self, version: DatasetVersion) -> bool:
        return self._put("dataset_versions", version.id, version, {})

    def get_dataset_version(self, version_id: str) -> DatasetVersion | None:
        return self._get("dataset_versions", version_id, DatasetVersion)

    def _put(self, table: str, row_id: str, model: DomainModel, extra: dict[str, str]) -> bool:
        """Yeni kayıtta True, birebir aynı kayıtta False; farklı içerik çakışmadır."""
        body = canonical_json(model.model_dump(mode="json")).decode("utf-8")
        row = self._conn.execute(f"SELECT body FROM {table} WHERE id = ?", (row_id,)).fetchone()
        if row is not None:
            if row[0] == body:
                return False
            raise IdempotencyConflict(
                f"{table}.{row_id} farklı içerikle zaten kayıtlı", {"table": table, "id": row_id}
            )
        columns = ["id", *extra, "body"]
        placeholders = ", ".join("?" * len(columns))
        try:
            self._conn.execute(
                f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
                [row_id, *extra.values(), body],
            )
        except sqlite3.Error:
            if self._tx_depth == 0:
                self._conn.rollback()
            raise
        if self._tx_depth == 0:
            self._conn.commit()
        return True

    def _get[M: DomainModel](self, table: str, row_id: str, model_type: type[M]) -> M | None:
        row = self._conn.execute(f"SELECT body FROM {table} WHERE id = ?", (row_id,)).fetchone()
        return None if row is None else model_type.model_validate_json(row[0])

    def _list[M: DomainModel](
        self, table: str, model_type: type[M], where: str = "", params: tuple[str, ...] = ()
    ) -> list[M]:
        clause = f" WHERE {where}" if where else ""
        rows = self._conn.execute(
            f"SELECT body FROM {table}{clause} ORDER BY id", params
        ).fetchall()
        return [model_type.model_validate_json(row[0]) for row in rows]
