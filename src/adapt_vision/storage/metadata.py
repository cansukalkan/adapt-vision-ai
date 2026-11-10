"""SQLite metadata deposu (ADR-006). Görüntü baytları burada tutulmaz (needs §6.1)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from types import TracebackType

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.data import Asset, Source
from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.hashing import canonical_json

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
"""


class MetadataStore:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path)
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)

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

    def assets_with_sha256(self, sha256: str) -> list[Asset]:
        rows = self._conn.execute(
            "SELECT body FROM assets WHERE sha256 = ? ORDER BY id", (sha256,)
        ).fetchall()
        return [Asset.model_validate_json(row[0]) for row in rows]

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
        with self._conn:
            self._conn.execute(
                f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
                [row_id, *extra.values(), body],
            )
        return True

    def _get[M: DomainModel](self, table: str, row_id: str, model_type: type[M]) -> M | None:
        row = self._conn.execute(f"SELECT body FROM {table} WHERE id = ?", (row_id,)).fetchone()
        return None if row is None else model_type.model_validate_json(row[0])
