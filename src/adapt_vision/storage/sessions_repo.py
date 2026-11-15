"""60 dakikalık çalışma oturumu (needs §27, FR-22, NFR-13).

- Aynı anda tek oturum açık olabilir.
- Oturum süresi duraklatılan süre çıkarılarak hesaplanır.
- **55. dakikadan sonra yeni iş başlamaz**; tahmini süresi 55. dakikayı aşacak iş de başlamaz.
- 60. dakika dolunca oturum kendiliğinden kapanır.

Zaman hesapları veri tabanı saatiyle yapılır.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.events import append_event
from adapt_vision.storage.models import WorkSession

SESSION_LIMIT_SECONDS = 3600
NEW_WORK_CUTOFF_SECONDS = 3300  # 55. dakika
OPEN_STATUSES = ("active", "paused")


@dataclass(frozen=True)
class SessionStatus:
    session_id: str
    status: str
    elapsed_seconds: float
    remaining_seconds: float
    limit_seconds: int
    can_start_new_work: bool
    started_at: datetime
    note: str | None

    def to_dict(self) -> dict:
        return {"session_id": self.session_id, "status": self.status,
                "elapsed_seconds": round(self.elapsed_seconds, 1),
                "remaining_seconds": round(self.remaining_seconds, 1),
                "new_work_cutoff_seconds": NEW_WORK_CUTOFF_SECONDS,
                "limit_seconds": self.limit_seconds,
                "can_start_new_work": self.can_start_new_work,
                "started_at": self.started_at.isoformat(), "note": self.note}


def _now(session: Session) -> datetime:
    return session.scalar(select(func.clock_timestamp()))


def _elapsed(row: WorkSession, now: datetime) -> float:
    paused_now = (now - row.paused_at).total_seconds() if row.paused_at else 0.0
    end = row.ended_at or now
    return max(0.0, (end - row.started_at).total_seconds() - row.paused_seconds - paused_now)


def _status(session: Session, row: WorkSession) -> SessionStatus:
    now = _now(session)
    elapsed = _elapsed(row, now)
    if row.status in OPEN_STATUSES and elapsed >= row.time_limit_seconds:
        # Durum geç okunsa bile oturum tam süre dolduğu anda kapanmış sayılır.
        row.status = "closed"
        row.ended_at = now - timedelta(seconds=elapsed - row.time_limit_seconds)
        row.paused_at = None
        elapsed = float(row.time_limit_seconds)
        append_event(session, event_type="session_closed", trace_id=row.id, status="completed",
                     summary="Oturum 60 dakikayı doldurdu ve kapandı", session_id=row.id)
    cutoff = min(NEW_WORK_CUTOFF_SECONDS, row.time_limit_seconds - 300)
    return SessionStatus(row.id, row.status, elapsed, max(0.0, row.time_limit_seconds - elapsed),
                         row.time_limit_seconds, row.status == "active" and elapsed < cutoff,
                         row.started_at, row.note)


def open_session(session: Session) -> WorkSession | None:
    return session.scalars(select(WorkSession).where(WorkSession.status.in_(OPEN_STATUSES))
                           .order_by(WorkSession.started_at.desc()).limit(1)).first()


def start_session(session: Session, note: str | None = None,
                  limit_seconds: int = SESSION_LIMIT_SECONDS) -> SessionStatus:
    current = open_session(session)
    if current is not None and _status(session, current).status in OPEN_STATUSES:
        raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT,
                       "Zaten açık bir oturum var; önce onu kapatın.", 409)
    row = WorkSession(id=f"session_{uuid.uuid4().hex[:10]}", status="active",
                      time_limit_seconds=limit_seconds, note=note)
    session.add(row)
    session.flush()
    session.refresh(row)
    append_event(session, event_type="session_started", trace_id=row.id, status="running",
                 summary="Çalışma oturumu başladı (en fazla 60 dakika)", session_id=row.id)
    return _status(session, row)


def get_status(session: Session, session_id: str | None = None) -> SessionStatus | None:
    row = session.get(WorkSession, session_id) if session_id else open_session(session)
    return _status(session, row) if row else None


def pause_session(session: Session, session_id: str) -> SessionStatus:
    row = _require(session, session_id)
    if row.status == "active":
        row.status = "paused"
        row.paused_at = _now(session)
        append_event(session, event_type="session_paused", trace_id=row.id, status="paused",
                     summary="Oturum duraklatıldı; yeni iş başlamaz", session_id=row.id)
    return _status(session, row)


def resume_session(session: Session, session_id: str) -> SessionStatus:
    row = _require(session, session_id)
    if row.status == "paused":
        now = _now(session)
        row.paused_seconds += int((now - row.paused_at).total_seconds())
        row.paused_at = None
        row.status = "active"
        append_event(session, event_type="session_resumed", trace_id=row.id, status="running",
                     summary="Oturum devam ediyor", session_id=row.id)
    return _status(session, row)


def close_session(session: Session, session_id: str) -> SessionStatus:
    row = _require(session, session_id)
    if row.status in OPEN_STATUSES:
        now = _now(session)
        if row.paused_at:
            row.paused_seconds += int((now - row.paused_at).total_seconds())
            row.paused_at = None
        row.status = "closed"
        row.ended_at = now
        append_event(session, event_type="session_closed", trace_id=row.id, status="completed",
                     summary="Oturum kapatıldı", session_id=row.id)
    return _status(session, row)


def _require(session: Session, session_id: str) -> WorkSession:
    row = session.get(WorkSession, session_id, with_for_update=True)
    if row is None:
        raise AppError(ErrorCode.NOT_FOUND, f"Oturum bulunamadı: {session_id}", 404)
    return row


def make_gate(factory: sessionmaker[Session], session_id: str):
    """Kampanya yürütücüsü için kapı: tahmini süre → (izin, gerekçe)."""

    def gate(estimate_seconds: float) -> tuple[bool, str]:
        with session_scope(factory) as session:
            status = get_status(session, session_id)
        if status is None or status.status != "active":
            return False, "Oturum açık değil."
        if not status.can_start_new_work:
            return False, "55. dakika geçti; yeni iş başlatılmaz."
        if status.elapsed_seconds + estimate_seconds > NEW_WORK_CUTOFF_SECONDS:
            return False, (f"Tahmini {estimate_seconds:.0f} sn'lik iş 55. dakikayı aşar; "
                           "bir sonraki oturuma bırakıldı.")
        return True, "Uygun."

    return gate
