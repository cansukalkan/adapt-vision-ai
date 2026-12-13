"""Ajanlar ofisinin yerleşimi ve olaylardan ajan durumunun türetilmesi.

Durum **yalnız canlı backend olaylarından** türetilir (needs §28.2). Sentetik
veya kayıt (replay) olayları canlı durumu değiştirmez.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, model_validator

from adapt_vision.config import PROJECT_ROOT

LAYOUT_PATH = PROJECT_ROOT / "configs" / "office" / "layout.json"
MIN_AGENTS_PER_DEPARTMENT = 5  # DEC-006: 6; DEC-019 §4 sadeleştirmesiyle 5
AGENT_STATUSES = (
    "idle", "queued", "assigned", "running", "waiting_tool", "waiting_human", "paused",
    "completed", "failed", "cancelled",
)


class Point(BaseModel):
    x: float
    z: float


class Size(BaseModel):
    w: float
    d: float


class Department(BaseModel):
    department_id: str
    name: str
    color: str
    accent: str
    center: Point
    size: Size
    entrance: Point
    description: str


class Agent(BaseModel):
    role_id: str
    display_name: str
    department_id: str
    backend_role: str
    desk: Point
    facing: Literal["+z", "-z"]
    shirt: str
    active_from_sprint: int
    duty: str


class Station(BaseModel):
    role_id: str
    display_name: str
    department_id: str | None
    kind: Literal["server_rack", "review_desk"]
    position: Point
    active_from_sprint: int
    duty: str


class Floor(BaseModel):
    width: float
    depth: float


class Layout(BaseModel):
    current_sprint: int = 2  # active_from_sprint bundan büyük roller yalnız sentetik demoda
    floor: Floor
    corridor_z: float
    departments: list[Department]
    agents: list[Agent]
    stations: list[Station]

    @model_validator(mode="after")
    def _check_references(self) -> Layout:
        departments = {d.department_id for d in self.departments}
        ids = [a.role_id for a in self.agents] + [s.role_id for s in self.stations]
        if len(ids) != len(set(ids)):
            raise ValueError("Yerleşimde tekrar eden rol kimliği var")
        for agent in self.agents:
            if agent.department_id not in departments:
                raise ValueError(f"{agent.role_id}: bilinmeyen departman {agent.department_id}")
        for department in departments:  # DEC-006: her departmanda en az 5 ajan (DEC-019 §4)
            count = sum(1 for a in self.agents if a.department_id == department)
            if count < MIN_AGENTS_PER_DEPARTMENT:
                raise ValueError(f"{department}: {count} ajan var, en az "
                                 f"{MIN_AGENTS_PER_DEPARTMENT} olmalı (DEC-006, DEC-019)")
        return self

    def role_ids(self) -> list[str]:
        return [a.role_id for a in self.agents] + [s.role_id for s in self.stations]


class AgentState(BaseModel):
    role_id: str
    status: str = "idle"
    current_task: str | None = None
    trace_id: str | None = None
    last_seq: int | None = None
    last_event_at: datetime | None = None


class _EventLike(Protocol):
    seq: int
    role_id: str | None
    status: str | None
    summary: str
    mode: str
    trace_id: str
    occurred_at: datetime | None


def load_layout(path: Path = LAYOUT_PATH) -> Layout:
    return Layout.model_validate(json.loads(path.read_text(encoding="utf-8")))


def derive_agent_states(layout: Layout, events: Iterable[_EventLike]) -> list[AgentState]:
    latest: dict[str, _EventLike] = {}
    for event in events:
        if event.role_id is None or event.mode != "live" or event.status not in AGENT_STATUSES:
            continue
        known = latest.get(event.role_id)
        if known is None or event.seq > known.seq:
            latest[event.role_id] = event
    states = []
    for role_id in layout.role_ids():
        event = latest.get(role_id)
        if event is None:
            states.append(AgentState(role_id=role_id))
        else:
            states.append(AgentState(role_id=role_id, status=event.status or "idle",
                                     current_task=event.summary, trace_id=event.trace_id,
                                     last_seq=event.seq, last_event_at=event.occurred_at))
    return states
