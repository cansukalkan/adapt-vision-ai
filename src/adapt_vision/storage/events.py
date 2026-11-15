"""Yalnız eklenen olay kaydı: yazma ve imleçle okuma.

Olay eklendiğinde veri tabanı ``adapt_events`` kanalına bildirim gönderir (migration 0002);
API bu bildirimle olayları tarayıcıya anlık iletir.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from adapt_vision.storage.models import Event

EVENT_SCHEMA_VERSION = "1.0"


def append_event(
    session: Session,
    *,
    event_type: str,
    trace_id: str,
    summary: str,
    role_id: str | None = None,
    target_role_id: str | None = None,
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
        target_role_id=target_role_id,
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


def list_events_after(session: Session, after_seq: int, limit: int,
                      trace_id: str | None = None) -> list[Event]:
    query = select(Event).where(Event.seq > after_seq)
    if trace_id:
        query = query.where(Event.trace_id == trace_id)
    return list(session.scalars(query.order_by(Event.seq).limit(limit)))


def last_event_seq(session: Session) -> int:
    return session.scalar(select(Event.seq).order_by(Event.seq.desc()).limit(1)) or 0
