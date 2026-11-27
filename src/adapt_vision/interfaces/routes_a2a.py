"""A2A ve TAG uçları (DEC-011 §2, §8): ajan kartları, görev yaşam döngüsü, görev dağıtım grafı."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from adapt_vision.domain import a2a, tags
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.domain.messages import load_permissions
from adapt_vision.domain.security import KeyStore
from adapt_vision.interfaces.deps import SESSION
from adapt_vision.storage.models import Event


def build_a2a_router() -> APIRouter:
    router = APIRouter(prefix="/api/a2a")

    @router.get("/agents")
    def agents(request: Request) -> dict[str, Any]:
        cards = a2a.cards(request.app.state.layout, tags.load(), load_permissions(),
                          KeyStore().public_keys())
        return {"protocol": a2a.A2A_VERSION, "agents": [c.model_dump() for c in cards],
                "signed_roles": sum(1 for c in cards if c.key_id)}

    @router.get("/tasks")
    def tasks(trace_id: str = Query(min_length=1, max_length=64),
              session: Session = SESSION) -> dict[str, Any]:
        events = list(session.scalars(select(Event).where(Event.trace_id == trace_id)
                                      .order_by(Event.seq)))
        found, violations = a2a.tasks_from_events(events)
        states: dict[str, int] = {}
        for task in found:
            states[task.state] = states.get(task.state, 0) + 1
        return {"protocol": a2a.A2A_VERSION, "trace_id": trace_id, "states": states,
                "violations": violations, "tasks": [t.model_dump() for t in found]}

    @router.get("/graph/{chain}")
    def graph(chain: str) -> dict[str, Any]:
        if chain not in tags.load()["graphs"]:
            raise AppError(ErrorCode.NOT_FOUND, f"Graf yok: {chain}", 404)
        return {**tags.graph_view(chain), "problems": tags.validate()}

    return router
