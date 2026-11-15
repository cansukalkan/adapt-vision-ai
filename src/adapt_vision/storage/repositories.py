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
from adapt_vision.storage.events import (  # noqa: F401 - API bu adlarla kullanır
    append_event,
    last_event_seq,
    list_events_after,
)
from adapt_vision.storage.models import Asset, Case, Source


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
    auto_analyze: bool = True,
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
    if auto_analyze:
        queue_analysis(session, case)
    return case, True


def queue_analysis(session: Session, case: Case) -> Case:
    """Vakanın ajan zincirini kuyruğa alır. Zaten sırada/çalışıyorsa yeni iş açmaz."""
    from adapt_vision.storage import jobs  # döngüsel import olmasın diye burada

    if jobs.active_job_for_case(session, case.id) is None:
        attempt = jobs.count_attempt_keys(session, case.id) + 1
        jobs.enqueue(session, jobs.CASE_PIPELINE, case.id, {"case_id": case.id},
                     dedupe_key=f"{jobs.CASE_PIPELINE}:{case.id}:{attempt}")
        case.status = "queued"
        session.flush()
    return case


def list_cases(session: Session, limit: int = 50) -> list[Case]:
    query = select(Case).order_by(Case.created_at.desc()).limit(limit)
    return list(session.scalars(query))


def get_case(session: Session, case_id: str) -> Case:
    case = session.get(Case, case_id)
    if case is None:
        raise not_found("Vaka", case_id)
    return case
