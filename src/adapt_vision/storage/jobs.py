"""Kalıcı iş kuyruğu (needs §30.2).

- İş sahiplenme ``FOR UPDATE SKIP LOCKED`` ile yapılır: iki worker aynı işi alamaz.
- Sahiplenen worker'a süreli bir **lease** (kira) verilir. Süresi dolan iş
  ``job_interrupted`` olayıyla yeniden kuyruğa döner.
- Zaman hesapları veri tabanı saatiyle yapılır (``clock_timestamp()``).
- Tam olarak bir kez yürütme garantisi verilmez. Aynı adımın ikinci kez kaydedilmesini
  ``agent_results`` tablosundaki tekillik kuralı engeller.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.storage.events import append_event
from adapt_vision.storage.models import Job

MAX_ATTEMPTS = 3
CASE_PIPELINE = "case_pipeline"
CASE_EVIDENCE = "case_evidence"  # "Ek kanıt iste": dönüşüm altında tutarlılık (Öncelik 6)
BANK_UPDATE = "bank_update"  # geri besleme: onaylı sağlamı bankaya ekle (DEC-018 §2)


def _lease_until(seconds: int):
    return func.clock_timestamp() + text(f"interval '{int(seconds)} seconds'")


def enqueue(
    session: Session, kind: str, case_id: str | None, payload: dict[str, Any],
    dedupe_key: str | None = None,
) -> tuple[Job, bool]:
    """İşi kuyruğa alır. Aynı ``dedupe_key`` ile ikinci iş açılmaz."""
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    statement = insert(Job).values(id=job_id, kind=kind, case_id=case_id, payload=payload,
                                   dedupe_key=dedupe_key, status="queued")
    if dedupe_key:
        statement = statement.on_conflict_do_nothing(index_elements=["dedupe_key"])
    inserted = session.execute(statement.returning(Job.id)).scalar()
    if inserted is None:
        existing = session.scalars(select(Job).where(Job.dedupe_key == dedupe_key)).one()
        return existing, False
    append_event(session, event_type="job_queued", trace_id=case_id or job_id, status="queued",
                 summary="Vaka ajan kuyruğuna alındı", run_id=job_id)
    return session.get(Job, job_id), True


def claim_next(session: Session, worker_id: str, lease_seconds: int,
               kinds: tuple[str, ...] | None = None,
               current_session_id: str | None = None) -> Job | None:
    """Sıradaki işi sahiplenir. ``kinds`` verilirse yalnız o türlerden (ör. oturum yokken
    deney kampanyası alınmaz, muayene vakaları alınır). Bu oturumda ertelenmiş iş
    (``deferred_session_id``) aynı oturumda tekrar alınmaz; yoksa duraklat-al döngüsü olur."""
    query = select(Job).where(Job.status == "queued")
    if kinds is not None:
        query = query.where(Job.kind.in_(kinds))
    if current_session_id is not None:
        deferred = Job.payload["deferred_session_id"].astext
        query = query.where(or_(deferred.is_(None), deferred != current_session_id))
    job = session.scalars(
        query.order_by(Job.created_at).with_for_update(skip_locked=True).limit(1)
    ).first()
    if job is None:
        return None
    job.status = "running"
    job.lease_owner = worker_id
    job.lease_expires_at = _lease_until(lease_seconds)
    job.attempts = job.attempts + 1
    job.updated_at = func.clock_timestamp()
    session.flush()
    session.refresh(job)
    return job


def _owned(session: Session, job_id: str, worker_id: str) -> Job:
    job = session.get(Job, job_id, with_for_update=True)
    if job is None or job.lease_owner != worker_id or job.status != "running":
        raise AppError(ErrorCode.INVALID_SCHEMA, "Bu iş artık bu worker'a ait değil.", 409)
    return job


def heartbeat(session: Session, job_id: str, worker_id: str, lease_seconds: int) -> None:
    job = _owned(session, job_id, worker_id)
    job.lease_expires_at = _lease_until(lease_seconds)
    job.updated_at = func.clock_timestamp()


def finish(session: Session, job_id: str, worker_id: str, status: str,
           error_code: str | None = None) -> None:
    job = _owned(session, job_id, worker_id)
    job.status = status
    job.error_code = error_code
    job.lease_owner = None
    job.lease_expires_at = None
    job.updated_at = func.clock_timestamp()


def _requeue(session: Session, jobs: list[Job], reason: str) -> list[str]:
    reconciled = []
    for job in jobs:
        exhausted = job.attempts >= MAX_ATTEMPTS
        job.status = "failed" if exhausted else "queued"
        job.error_code = "TOO_MANY_ATTEMPTS" if exhausted else None
        job.lease_owner = None
        job.lease_expires_at = None
        job.updated_at = func.clock_timestamp()
        summary = (f"İş {job.attempts} kez yarıda kaldı; durduruldu" if exhausted
                   else f"İş yarıda kaldı ({reason}); yeniden kuyruğa alındı")
        append_event(session, event_type="job_interrupted", trace_id=job.case_id or job.id,
                     status="failed" if exhausted else "queued", summary=summary, run_id=job.id,
                     error_code=job.error_code)
        reconciled.append(job.id)
    session.flush()
    return reconciled


def reconcile_expired(session: Session) -> list[str]:
    """Lease süresi dolmuş ``running`` işleri kuyruğa döndürür (veya çok denendiyse durdurur)."""
    expired = session.scalars(
        select(Job).where(Job.status == "running", Job.lease_expires_at < func.clock_timestamp())
        .with_for_update(skip_locked=True)
    ).all()
    return _requeue(session, list(expired), "kira süresi doldu")


def reconcile_orphaned(session: Session, worker_id: str) -> list[str]:
    """Worker yeniden başlarken, önceki çalışmasından kalan kendi işlerini hemen geri alır."""
    orphaned = session.scalars(
        select(Job).where(Job.status == "running", Job.lease_owner == worker_id)
        .with_for_update(skip_locked=True)
    ).all()
    return _requeue(session, list(orphaned), "worker yeniden başladı")


def active_job_for_case(session: Session, case_id: str) -> Job | None:
    return session.scalars(
        select(Job).where(Job.case_id == case_id, Job.status.in_(("queued", "running")))
    ).first()


def count_attempt_keys(session: Session, case_id: str) -> int:
    return session.scalar(
        select(func.count()).select_from(Job).where(Job.case_id == case_id,
                                                    Job.kind == CASE_PIPELINE)
    ) or 0


def release(session: Session, job_id: str, worker_id: str,
            defer_session_id: str | None = None) -> None:
    """Worker düzgünce kapanırken işi kuyruğa geri bırakır; sonraki açılışta kaldığı yerden
    sürer. ``defer_session_id``: iş bu oturumda tekrar alınmasın (oturum kapısı reddetti)."""
    job = _owned(session, job_id, worker_id)
    job.status = "queued"
    payload = dict(job.payload)
    if defer_session_id:
        payload["deferred_session_id"] = defer_session_id
    else:
        payload.pop("deferred_session_id", None)
    job.payload = payload
    job.attempts = max(job.attempts - 1, 0)  # düzgün kapanış bir deneme hakkı yemez
    job.lease_owner = None
    job.lease_expires_at = None
    job.updated_at = func.clock_timestamp()
    append_event(session, event_type="job_paused", trace_id=job.case_id or job.id,
                 status="paused", run_id=job.id,
                 summary="Ajan süreci kapatıldı; iş bir sonraki açılışta kaldığı yerden sürecek")
