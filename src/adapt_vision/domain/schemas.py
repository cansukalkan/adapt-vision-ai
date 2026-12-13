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
    "approved": "İnsan onayladı",
    "rejected": "İnsan reddetti",
    "needs_evidence": "Ek kanıt istendi",
    "auto_decided": "Otomatik karar (net vaka)",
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


class AnalysisOut(BaseModel):
    """Görsel modelin sonucu. Skor bir olasılık değildir.

    v1'de karar sınırı normal referans üst sınırıdır (kalibre edilmemiş). v3'te (DEC-010)
    sınır, dev_search'te kalibre edilmiş eşiktir ve ``model_metrics`` o eşikle ölçülmüş
    başarıyı (dev_confirm, varsa final) taşır.
    """

    prediction_id: str
    score: float
    normal_reference_max: float | None
    ratio_to_reference: float | None  # skor / karar sınırı
    reference_position: str | None  # "above" | "within" | None (karar sınırına göre)
    decision_threshold: float | None = None
    threshold_source: str | None = None  # "normal_reference_max" | "dev_search_youden" | ...
    predicted_defect: bool | None = None
    model_metrics: dict[str, Any] | None = None
    heatmap_url: str | None
    overlay_url: str | None
    model_version: str
    notes: list[str]
    created_at: datetime


class TrailStep(BaseModel):
    step: str
    role_id: str
    status: str
    summary: str
    flags: list[str] = []
    duration_ms: int | None
    created_at: datetime


REVIEW_LABELS = {"approve": "Onaylandı", "reject": "Reddedildi",
                 "needs_evidence": "Ek kanıt istendi"}
REVIEW_TO_STATUS = {"approve": "approved", "reject": "rejected",
                    "needs_evidence": "needs_evidence"}


class ReviewIn(StrictModel):
    decision: str = Field(pattern="^(approve|reject|needs_evidence)$")
    note: str | None = Field(default=None, max_length=1000)


class ReviewOut(BaseModel):
    id: str
    decision: str
    decision_label: str
    note: str | None
    reviewer: str
    prediction_id: str | None
    created_at: datetime


class CaseOut(BaseModel):
    id: str
    asset_id: str
    title: str
    note: str | None
    status: str
    status_label: str
    analysis: AnalysisOut | None = None
    quality: dict[str, Any] | None = None  # Veri Uzmanı'nın ölçümleri ve uyarıları
    trail: list[TrailStep] = []  # ajan izi: hangi rol hangi adımı ne sürede yaptı
    route: dict[str, Any] | None = None  # Yönlendirici kararı: rota, çağrılanlar, çağrılmayanlar
    verdict: dict[str, Any] | None = None  # Denetçi: açık / yetersiz kanıt
    evidence: dict[str, Any] | None = None  # iddialar, dayanakları ve pasajlar (Sprint 5)
    advice: dict[str, Any] | None = None  # Bakım Danışmanı'nın inceleme önceliği önerisi
    judge: dict[str, Any] | None = None  # Hakem: tamamlanma kriterleri (DoD) denetimi (DEC-011)
    # "Ek kanıt iste": dönüşüm altında tutarlılık (gerçek başka açı değil; Öncelik 6)
    consistency: dict[str, Any] | None = None
    triage: dict[str, Any] | None = None  # DEC-018 §1: insana mı, otomatik mi
    explanation: dict[str, Any] | None = None  # DEC-019 §3: açıklama (karar vermez)
    reviews: list[ReviewOut] = []  # İnsan Onay Masası kararları (en yeni önce)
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


class WorkerStatus(BaseModel):
    online: bool
    status: str | None
    last_seen_at: datetime | None
    current_job_id: str | None


class QueueStatus(BaseModel):
    queued: int
    running: int


class OfficeState(BaseModel):
    mode: str
    server_time: datetime
    last_seq: int
    agents: list[AgentState]
    worker: WorkerStatus
    queue: QueueStatus


class Health(BaseModel):
    status: str
    database: str
    schema_revision: str | None
    expected_revision: str
