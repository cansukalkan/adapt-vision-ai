"""API'nin dışarıya verdiği ve aldığı veri şemaları (Pydantic)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from adapt_vision.office.layout import AgentState

CASE_STATUS_LABELS = {
    "created": "Henüz analiz edilmedi",
    "queued": "Analiz sırasında",
    "awaiting_review": "İnsan incelemesi bekliyor",
    "analyzing": "Analiz ediliyor",
    "analyzed": "Analiz edildi",
    "failed": "Analiz başarısız",
    "cancelled": "İptal edildi",
}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AssetOut(BaseModel):
    id: str
    category: str | None
    defect_type: str | None
    is_anomaly: bool | None
    official_split: str | None
    width: int
    height: int
    sha256: str
    source_id: str
    image_url: str
    mask_url: str | None


class CaseCreate(StrictModel):
    asset_id: str = Field(min_length=1, max_length=64)
    title: str | None = Field(default=None, max_length=200)
    note: str | None = Field(default=None, max_length=2000)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)


class CaseOut(BaseModel):
    id: str
    asset_id: str
    title: str
    note: str | None
    status: str
    status_label: str
    analysis: dict[str, Any] | None = None  # S2'de gerçek model sonucu gelecek
    created_at: datetime
    asset: AssetOut


class EventOut(BaseModel):
    seq: int
    event_id: str
    schema_version: str
    trace_id: str
    session_id: str | None
    run_id: str | None
    task_id: str | None
    role_id: str | None
    event_type: str
    status: str | None
    occurred_at: datetime
    summary: str
    progress: dict[str, Any] | None
    artifact_refs: list[Any]
    cost_delta: dict[str, Any] | None
    error_code: str | None
    target_role_id: str | None
    mode: str


class EventPage(BaseModel):
    events: list[EventOut]
    last_seq: int


class OfficeState(BaseModel):
    mode: str
    server_time: datetime
    last_seq: int
    agents: list[AgentState]


class Health(BaseModel):
    status: str
    database: str
    schema_revision: str | None
    expected_revision: str
