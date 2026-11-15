"""Türetilmiş veri sürümlerinin lineage kaydı (needs §12.4, plan S3-B).

Kök: kilitli split (``kind = "split"``). Çocuk: bir kategorinin geliştirme görüntülerine
ölçüm anında uygulanan koşul (``kind = "<kategori>/<koşul>"``). Bozulmuş görüntü diske
yazılmaz; sürüm kaydı dönüşümü, parametreyi ve kod sürümünü saklar, böylece aynı veri
yeniden üretilebilir. Aynı kayıt ikinci kez eklenmez.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from adapt_vision.experiments.conditions import CONDITIONS_VERSION
from adapt_vision.storage.models import DatasetVersion


def _upsert(session: Session, *, kind: str, source_sha256: str, code_version: str,
            params: dict[str, Any], parent_id: str | None) -> DatasetVersion:
    session.execute(insert(DatasetVersion).values(
        id=f"dsv_{uuid.uuid4().hex[:12]}", kind=kind, source_sha256=source_sha256,
        code_version=code_version, params=params, parent_id=parent_id,
    ).on_conflict_do_nothing(constraint="uq_dataset_versions"))
    return session.scalars(select(DatasetVersion).where(
        DatasetVersion.kind == kind, DatasetVersion.source_sha256 == source_sha256,
        DatasetVersion.code_version == code_version)).one()


def register_condition(session: Session, *, category: str, condition: str,
                       transform: dict[str, Any] | None, split_sha256: str,
                       split_id: str = "split_v1") -> DatasetVersion:
    root = _upsert(session, kind="split", source_sha256=split_sha256, code_version=split_id,
                   params={"split_id": split_id}, parent_id=None)
    return _upsert(session, kind=f"{category}/{condition}", source_sha256=split_sha256,
                   code_version=CONDITIONS_VERSION,
                   params={"category": category, "condition": condition,
                           "transform": transform, "partitions": ["dev_search"],
                           "materialized": False}, parent_id=root.id)
