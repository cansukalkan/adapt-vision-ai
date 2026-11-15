"""Ofis rolleri ve olaylardan avatar durumunun türetilmesi.

Avatar durumu **yalnız** backend olaylarından gelir (needs §28.2). Bir rol için
hiç olay yoksa o rol ``idle`` (boşta) görünür; arayüz "çalışıyor" uyduramaz.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel

from adapt_vision.config import PROJECT_ROOT

ROLES_PATH = PROJECT_ROOT / "configs" / "office" / "roles.json"
ROLE_STATUSES = (
    "idle", "queued", "assigned", "running", "waiting_tool", "waiting_human", "paused",
    "completed", "failed", "cancelled",
)


class Desk(BaseModel):
    x: float
    z: float


class RoleDef(BaseModel):
    role_id: str
    display_name: str
    backend_roles: list[str]
    desk: Desk
    color: str
    description: str


class RoleState(RoleDef):
    status: str = "idle"
    current_task: str | None = None
    last_seq: int | None = None


class _EventLike(Protocol):
    seq: int
    role_id: str | None
    status: str | None
    summary: str


def load_roles(path: Path = ROLES_PATH) -> list[RoleDef]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return [RoleDef.model_validate(item) for item in data["roles"]]


def derive_role_states(roles: list[RoleDef], events: Iterable[_EventLike]) -> list[RoleState]:
    latest: dict[str, _EventLike] = {}
    for event in events:
        if event.role_id is None:
            continue
        known = latest.get(event.role_id)
        if known is None or event.seq > known.seq:
            latest[event.role_id] = event
    states = []
    for role in roles:
        event = latest.get(role.role_id)
        if event is None or event.status not in ROLE_STATUSES:
            states.append(RoleState(**role.model_dump()))
        else:
            states.append(RoleState(**role.model_dump(), status=event.status,
                                    current_task=event.summary, last_seq=event.seq))
    return states
