"""Veri tabanı işlemleri: demo verisini kaydetme, vaka ve olay yazma/okuma.

Fonksiyonlar dışarıdan verilen ``Session`` içinde çalışır; commit/rollback
kararını çağıran (``session_scope``) verir. Böylece "vaka + olayı" tek bir
transaction'da yazılır: biri başarısız olursa ikisi de kaydedilmez.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from adapt_vision.domain.errors import AppError, ErrorCode, not_found
from adapt_vision.storage.models import Asset, Case, Event, Source

EVENT_SCHEMA_VERSION = "1.0"


@dataclass(frozen=True)
class SeedReport:
    inserted: int
    skipped: int


def asset_id_for(sha256: str) -> str:
    return f"ast_{sha256[:16]}"


def group_id_for(sha256: str) -> str:
    """split taslağındaki grup kimliğiyle aynı kural."""
    return f"grp_{sha256[:16]}"


def seed_fixtures(session: Session, index: dict[str, Any], source: dict[str, Any]) -> SeedReport:
    """Demo görüntülerini kaydeder. Tekrar çalıştırılırsa kayıt çoğaltmaz."""
    session.execute(insert(Source).values(**source).on_conflict_do_nothing(index_elements=["id"]))
    root = index["root"].rstrip("/")
    inserted = 0
    for entry in index["fixtures"]:
        values = {
            "id": asset_id_for(entry["sha256"]),
            "source_id": source["id"],
            "raw_uri": f"{root}/{entry['path']}",
            "sha256": entry["sha256"],
            "mime": "image/png",
            "width": entry["width"],
            "height": entry["height"],
            "group_id": group_id_for(entry["sha256"]),
            "asset_type": "image",
            "category": entry["category"],
            "official_split": entry["official_split"],
            "defect_type": entry["defect_type"],
            "is_anomaly": entry["is_anomaly"],
            "mask_uri": f"{root}/{entry['mask_path']}" if entry.get("mask_path") else None,
            "source_path": entry.get("source_path"),
        }
        result = session.execute(
            insert(Asset).values(**values).on_conflict_do_nothing().returning(Asset.id)
        )
        inserted += len(result.all())
    return SeedReport(inserted=inserted, skipped=len(index["fixtures"]) - inserted)


def list_assets(session: Session) -> list[Asset]:
    return list(session.scalars(select(Asset).order_by(Asset.category, Asset.id)))


def get_asset(session: Session, asset_id: str) -> Asset:
    asset = session.get(Asset, asset_id)
    if asset is None:
        raise not_found("Görüntü", asset_id)
    return asset


def append_event(
    session: Session,
    *,
    event_type: str,
    trace_id: str,
    summary: str,
    role_id: str | None = None,
    status: str | None = None,
    mode: str = "live",
    session_id: str | None = None,
    run_id: str | None = None,
    task_id: str | None = None,
    progress: dict[str, Any] | None = None,
    artifact_refs: list[str] | None = None,
    cost_delta: dict[str, Any] | None = None,
    error_code: str | None = None,
) -> Event:
    event = Event(
        event_id=f"evt_{uuid.uuid4().hex}",
        schema_version=EVENT_SCHEMA_VERSION,
        trace_id=trace_id,
        session_id=session_id,
        run_id=run_id,
        task_id=task_id,
        role_id=role_id,
        event_type=event_type,
        status=status,
        summary=summary,
        progress=progress,
        artifact_refs=artifact_refs or [],
        cost_delta=cost_delta,
        error_code=error_code,
        mode=mode,
    )
    session.add(event)
    session.flush()  # seq ve occurred_at veri tabanından gelir
    session.refresh(event)
    return event


def list_events_after(session: Session, after_seq: int, limit: int) -> list[Event]:
    query = select(Event).where(Event.seq > after_seq).order_by(Event.seq).limit(limit)
    return list(session.scalars(query))


def last_event_seq(session: Session) -> int:
    return session.scalar(select(Event.seq).order_by(Event.seq.desc()).limit(1)) or 0


def _request_hash(asset_id: str, title: str, note: str | None) -> str:
    payload = json.dumps({"asset_id": asset_id, "title": title, "note": note}, sort_keys=True,
                         ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _existing_for_key(session: Session, key: str, request_hash: str) -> Case | None:
    existing = session.scalar(select(Case).where(Case.idempotency_key == key))
    if existing is None:
        return None
    if existing.request_hash != request_hash:
        raise AppError(
            ErrorCode.IDEMPOTENCY_CONFLICT,
            "Bu istek anahtarı daha önce farklı bilgilerle kullanılmış.",
            409,
        )
    return existing


def create_case(
    session: Session,
    asset_id: str,
    title: str,
    note: str | None,
    idempotency_key: str | None,
) -> tuple[Case, bool]:
    """Vaka oluşturur ve aynı transaction'da ``case_created`` olayını yazar.

    Dönüş: (vaka, yeni_mi). Aynı anahtar + aynı içerik tekrar gelirse yeni vaka
    açılmaz, var olan döner.
    """
    get_asset(session, asset_id)
    request_hash = _request_hash(asset_id, title, note)
    if idempotency_key:
        existing = _existing_for_key(session, idempotency_key, request_hash)
        if existing is not None:
            return existing, False

    case = Case(
        id=f"case_{uuid.uuid4().hex[:12]}",
        asset_id=asset_id,
        title=title,
        note=note,
        status="created",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
    )
    try:
        with session.begin_nested():
            session.add(case)
            session.flush()
    except IntegrityError:
        # Aynı anahtarla eşzamanlı başka bir istek önce yazdıysa onu döndür.
        if idempotency_key:
            existing = _existing_for_key(session, idempotency_key, request_hash)
            if existing is not None:
                return existing, False
        raise
    session.refresh(case)
    append_event(
        session,
        event_type="case_created",
        trace_id=case.id,
        status="created",
        summary=f"Yeni vaka oluşturuldu: {title}",
        artifact_refs=[asset_id],
    )
    return case, True


def list_cases(session: Session, limit: int = 50) -> list[Case]:
    query = select(Case).order_by(Case.created_at.desc()).limit(limit)
    return list(session.scalars(query))


def get_case(session: Session, case_id: str) -> Case:
    case = session.get(Case, case_id)
    if case is None:
        raise not_found("Vaka", case_id)
    return case
