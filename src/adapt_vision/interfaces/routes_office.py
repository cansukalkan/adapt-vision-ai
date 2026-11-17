"""Ajanlar ofisi uçları: yerleşim, anlık durum, olay geçmişi ve canlı olay akışı (SSE).

Canlı akış: Olay tablosuna her eklemede veri tabanı ``adapt_events`` kanalına bildirim
gönderir (migration 0002). ``/api/office/stream`` bu bildirimi dinler ve yeni olayları
Server-Sent Events olarak iletir. Her mesajın ``id`` alanı olayın ``seq`` numarasıdır;
tarayıcı bağlantı koparsa ``Last-Event-ID`` ile kaldığı yerden devam eder.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import psycopg
from fastapi import APIRouter, Depends, Header, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from adapt_vision.domain.schemas import (
    EventOut,
    EventPage,
    OfficeState,
    QueueStatus,
    WorkerStatus,
)
from adapt_vision.interfaces.deps import get_session
from adapt_vision.office.layout import Layout, derive_agent_states
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import Event, Job, Worker

ROLE_EVENT_WINDOW = 500
WORKER_ONLINE_SECONDS = 15
HEARTBEAT_SECONDS = 15.0
WAIT_SLICE_SECONDS = 1.0  # bağlantının kopup kopmadığına bu sıklıkla bakılır
STREAM_BATCH = 200


def _worker_status(session: Session) -> WorkerStatus:
    row = session.scalars(select(Worker).order_by(Worker.last_seen_at.desc()).limit(1)).first()
    if row is None:
        return WorkerStatus(online=False, status=None, last_seen_at=None, current_job_id=None)
    now = session.scalar(select(func.clock_timestamp()))
    fresh = now - row.last_seen_at < timedelta(seconds=WORKER_ONLINE_SECONDS)
    if not fresh and row.status == "busy" and row.current_job_id:
        # Uzun bir deney adımı sürerken süreç kalp atışı yazamaz; ama işin kirası (lease)
        # her adımda yenilenir. Kirası geçerli bir iş varsa süreç çalışıyor demektir.
        job = session.get(Job, row.current_job_id)
        fresh = bool(job and job.status == "running" and job.lease_owner == row.id
                     and job.lease_expires_at and job.lease_expires_at > now)
    return WorkerStatus(online=fresh and row.status != "stopped", status=row.status,
                        last_seen_at=row.last_seen_at, current_job_id=row.current_job_id)


def _event_json(event: Event) -> str:
    return json.dumps(EventOut.model_validate(event, from_attributes=True).model_dump(mode="json"),
                      ensure_ascii=False)


def build_office_router() -> APIRouter:
    router = APIRouter(prefix="/api/office")

    @router.get("/layout", response_model=Layout)
    def office_layout(request: Request) -> Layout:
        return request.app.state.layout

    @router.get("/state", response_model=OfficeState)
    def office_state(request: Request, session: Session = Depends(get_session)) -> OfficeState:
        role_events = session.scalars(
            select(Event).where(Event.role_id.is_not(None), Event.mode == "live")
            .order_by(Event.seq.desc()).limit(ROLE_EVENT_WINDOW)
        )
        counts = dict(session.execute(
            select(Job.status, func.count()).where(Job.status.in_(("queued", "running")))
            .group_by(Job.status)).all())
        return OfficeState(
            mode="live", server_time=datetime.now(UTC), last_seq=repo.last_event_seq(session),
            agents=derive_agent_states(request.app.state.layout, role_events),
            worker=_worker_status(session),
            queue=QueueStatus(queued=counts.get("queued", 0), running=counts.get("running", 0)),
        )

    @router.get("/events", response_model=EventPage)
    def office_events(after_seq: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
                      trace_id: str | None = Query(None, max_length=64),
                      session: Session = Depends(get_session)) -> EventPage:
        events = repo.list_events_after(session, after_seq, limit, trace_id)
        return EventPage(events=[EventOut.model_validate(e, from_attributes=True)
                                 for e in events],
                         last_seq=repo.last_event_seq(session))

    @router.get("/stream")
    async def office_stream(
        request: Request,
        after_seq: int = Query(0, ge=0),
        last_event_id: str | None = Header(default=None),
    ) -> StreamingResponse:
        cursor = int(last_event_id) if last_event_id and last_event_id.isdigit() else after_seq
        factory = request.app.state.session_factory
        url = request.app.state.settings.database_url.replace("postgresql+psycopg://",
                                                              "postgresql://")

        def fetch(after: int) -> list[str]:
            with session_scope(factory) as session:
                rows = repo.list_events_after(session, after, STREAM_BATCH)
                return [(e.seq, _event_json(e)) for e in rows]

        def wait_for_notify(listener: psycopg.Connection) -> bool:
            return bool(list(listener.notifies(timeout=WAIT_SLICE_SECONDS, stop_after=1)))

        async def stream() -> AsyncIterator[str]:
            # Psycopg'nin async modu Windows'un varsayılan olay döngüsüyle çalışmadığı için
            # dinleyici senkron bağlantıdır ve iş parçacığında kısa dilimlerle beklenir.
            nonlocal cursor
            yield "retry: 2000\n\n"
            listener = await run_in_threadpool(psycopg.connect, url, autocommit=True)
            try:
                await run_in_threadpool(listener.execute, "LISTEN adapt_events")
                idle = 0.0
                while not await request.is_disconnected():
                    batch = await run_in_threadpool(fetch, cursor)
                    for seq, data in batch:
                        cursor = seq
                        yield f"id: {seq}\nevent: office\ndata: {data}\n\n"
                    if batch:
                        idle = 0.0
                    if len(batch) == STREAM_BATCH:
                        continue  # daha fazla olay var; beklemeden devam et
                    if not await run_in_threadpool(wait_for_notify, listener):
                        idle += WAIT_SLICE_SECONDS
                        if idle >= HEARTBEAT_SECONDS:
                            idle = 0.0
                            yield ": kalp atışı\n\n"
            finally:
                await run_in_threadpool(listener.close)

        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @router.websocket("/ws")
    async def office_ws(websocket: WebSocket, after_seq: int = Query(0, ge=0)) -> None:
        """WebSocket kanalı (DEC-011 §9): SSE ile aynı olaylar, aynı sıra numarasıyla.

        İstemci ``after_seq`` ile bağlanır; koparsa son aldığı sıra numarasıyla yeniden bağlanır
        ve kaldığı yerden devam eder. Sunucu her ``HEARTBEAT_SECONDS``'ta ``ping`` gönderir.
        """
        app = websocket.app
        factory = app.state.session_factory
        url = app.state.settings.database_url.replace("postgresql+psycopg://", "postgresql://")
        cursor = after_seq

        def fetch(after: int):
            with session_scope(factory) as session:
                return [(e.seq, _event_json(e)) for e in
                        repo.list_events_after(session, after, STREAM_BATCH)]

        def wait_for_notify(listener: psycopg.Connection) -> bool:
            return bool(list(listener.notifies(timeout=WAIT_SLICE_SECONDS, stop_after=1)))

        await websocket.accept()
        listener = await run_in_threadpool(psycopg.connect, url, autocommit=True)
        try:
            await run_in_threadpool(listener.execute, "LISTEN adapt_events")
            await websocket.send_json({"type": "hello", "after_seq": cursor,
                                       "transport": "websocket"})
            idle = 0.0
            while True:
                batch = await run_in_threadpool(fetch, cursor)
                for seq, data in batch:
                    cursor = seq
                    await websocket.send_text(f'{{"type":"office","seq":{seq},"event":{data}}}')
                if batch:
                    idle = 0.0
                if len(batch) == STREAM_BATCH:
                    continue
                if not await run_in_threadpool(wait_for_notify, listener):
                    idle += WAIT_SLICE_SECONDS
                    if idle >= HEARTBEAT_SECONDS:
                        idle = 0.0
                        await websocket.send_json({"type": "ping", "last_seq": cursor})
        except (WebSocketDisconnect, RuntimeError):
            pass  # istemci ayrıldı; yeniden bağlanınca after_seq ile devam eder
        finally:
            await run_in_threadpool(listener.close)

    return router
