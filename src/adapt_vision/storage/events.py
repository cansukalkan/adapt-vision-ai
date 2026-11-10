"""Append-only JSONL olay günlüğü (needs §17 olay zarfı, NFR-04)."""

from __future__ import annotations

import json
import os
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from pydantic import Field, StringConstraints

from adapt_vision.domain.base import DomainModel, Identifier, UtcDatetime

EventType = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)*$")]
AttributeValue = str | int | float | bool | None


class Event(DomainModel):
    event_id: Identifier
    event_type: EventType
    occurred_at: UtcDatetime
    trace_id: Identifier
    entity_id: Identifier
    payload_ref: str | None = None
    attributes: dict[str, AttributeValue] = Field(default_factory=dict)


def make_event(
    event_type: str,
    trace_id: str,
    entity_id: str,
    *,
    payload_ref: str | None = None,
    attributes: Mapping[str, AttributeValue] | None = None,
    now: datetime | None = None,
) -> Event:
    return Event(
        event_id=f"evt_{uuid.uuid4().hex}",
        event_type=event_type,
        occurred_at=now or datetime.now(UTC),
        trace_id=trace_id,
        entity_id=entity_id,
        payload_ref=payload_ref,
        attributes=dict(attributes or {}),
    )


class EventLog:
    """Yalnız ekleme yapılan günlük; ham görüntü veya gizli pasaj yazılmaz (needs §17)."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def append(self, event: Event) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        with self._path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def read_all(self) -> list[Event]:
        if not self._path.exists():
            return []
        lines = self._path.read_text(encoding="utf-8").split("\n")
        # Son eleman: dosya '\n' ile bittiyse boş, bitmediyse çökmeyle yarım kalmış yazım.
        complete = lines[:-1]
        return [Event.model_validate_json(line) for line in complete if line.strip()]
