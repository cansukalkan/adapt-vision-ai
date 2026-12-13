"""PostgreSQL tabloları (SQLAlchemy ORM).

Görüntü baytları tabloya yazılmaz; yalnız dosya yolu (URI) ve SHA-256 tutulur
(needs §6.1). Bütün zamanlar UTC ve saat dilimi bilgilidir.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

CASE_STATUSES = (
    "created", "queued", "analyzing", "awaiting_review", "analyzed", "failed", "cancelled",
    "approved", "rejected", "needs_evidence", "auto_decided",
)
REVIEW_DECISIONS = ("approve", "reject", "needs_evidence")
MESSAGE_GATES = ("accepted", "corrected", "rejected", "fallback")
AGENT_RESULT_STATUSES = ("completed", "failed", "skipped")
SESSION_STATUSES = ("active", "paused", "closed")
JOB_STATUSES = ("queued", "running", "paused", "completed", "failed", "cancelled", "interrupted")
EVENT_MODES = ("live", "replay", "synthetic")


def _in(column: str, values: tuple[str, ...]) -> str:
    quoted = ", ".join(f"'{v}'" for v in values)
    return f"{column} IN ({quoted})"


class Base(DeclarativeBase):
    pass


def _created() -> Mapped[datetime]:
    # clock_timestamp(): satırın gerçek yazılma anı. now() transaction başlangıcını verir ve
    # aynı transaction'daki kayıtları ayırt edemez.
    return mapped_column(DateTime(timezone=True), nullable=False,
                         server_default=func.clock_timestamp())


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    uri: Mapped[str] = mapped_column(Text, nullable=False)
    license_id: Mapped[str] = mapped_column(String(64), nullable=False)
    access_scope: Mapped[str] = mapped_column(String(32), nullable=False)
    source_version: Mapped[str] = mapped_column(String(128), nullable=False)
    attribution: Mapped[str] = mapped_column(Text, nullable=False)
    acquired_at: Mapped[datetime] = _created()


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        UniqueConstraint("source_id", "sha256", "raw_uri", name="uq_assets_source_sha_uri"),
        CheckConstraint(_in("asset_type", ("image", "mask")), name="ck_assets_type"),
        CheckConstraint("char_length(sha256) = 64", name="ck_assets_sha256_len"),
        CheckConstraint("width > 0 AND height > 0", name="ck_assets_dimensions"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"), nullable=False)
    raw_uri: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    mime: Mapped[str] = mapped_column(String(64), nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    group_id: Mapped[str] = mapped_column(String(64), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(16), nullable=False)
    category: Mapped[str | None] = mapped_column(String(64))
    official_split: Mapped[str | None] = mapped_column(String(16))
    defect_type: Mapped[str | None] = mapped_column(String(64))
    is_anomaly: Mapped[bool | None] = mapped_column(Boolean)
    mask_uri: Mapped[str | None] = mapped_column(Text)
    source_path: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (CheckConstraint(_in("status", CASE_STATUSES), name="ck_cases_status"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="created")
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True)
    request_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = _created()


class WorkSession(Base):
    """Kullanıcının en fazla 60 dakikalık çalışma oturumu (needs §27)."""

    __tablename__ = "sessions"
    __table_args__ = (
        CheckConstraint(_in("status", SESSION_STATUSES), name="ck_sessions_status"),
        CheckConstraint("time_limit_seconds > 0 AND time_limit_seconds <= 3600",
                        name="ck_sessions_time_limit"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="active")
    time_limit_seconds: Mapped[int] = mapped_column(Integer, nullable=False,
                                                    server_default=text("3600"))
    started_at: Mapped[datetime] = _created()
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    paused_seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    note: Mapped[str | None] = mapped_column(Text)


class Job(Base):
    """Kalıcı hesaplama işi; S2'de worker tarafından kullanılacak."""

    __tablename__ = "jobs"
    __table_args__ = (CheckConstraint(_in("status", JOB_STATUSES), name="ck_jobs_status"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="queued")
    case_id: Mapped[str | None] = mapped_column(ForeignKey("cases.id"))
    session_id: Mapped[str | None] = mapped_column(ForeignKey("sessions.id"))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                    server_default=text("'{}'::jsonb"))
    lease_owner: Mapped[str | None] = mapped_column(String(128))
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dedupe_key: Mapped[str | None] = mapped_column(String(128), unique=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    error_code: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = _created()


class AgentResult(Base):
    """Bir işin tek bir adımının sonucu. Aynı adım bir iş içinde yalnız bir kez kaydedilir;
    böylece yarıda kalan iş yeniden başlayınca tamamlanmış adımlar tekrar yapılmaz."""

    __tablename__ = "agent_results"
    __table_args__ = (
        UniqueConstraint("job_id", "step", name="uq_agent_results_job_step"),
        CheckConstraint(_in("status", AGENT_RESULT_STATUSES), name="ck_agent_results_status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"), nullable=False)
    case_id: Mapped[str | None] = mapped_column(ForeignKey("cases.id"))
    step: Mapped[str] = mapped_column(String(64), nullable=False)
    role_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    output: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                   server_default=text("'{}'::jsonb"))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = _created()


class Prediction(Base):
    """Görsel modelin bir görüntü için ürettiği sonuç. Skor bir olasılık değildir."""

    __tablename__ = "predictions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), nullable=False)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), nullable=False)
    model_version: Mapped[str] = mapped_column(String(128), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    normal_reference_max: Mapped[float | None] = mapped_column(Float)
    heatmap_uri: Mapped[str | None] = mapped_column(Text)
    overlay_uri: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                    server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = _created()


class Event(Base):
    """Yalnız eklenen olay kaydı. Ofis ekranı durumunu buradan okur (needs §28.3)."""

    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint(_in("mode", EVENT_MODES), name="ck_events_mode"),
        Index("ix_events_trace_seq", "trace_id", "seq"),
    )

    seq: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    event_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False)
    session_id: Mapped[str | None] = mapped_column(String(64))
    run_id: Mapped[str | None] = mapped_column(String(64))
    task_id: Mapped[str | None] = mapped_column(String(64))
    role_id: Mapped[str | None] = mapped_column(String(64))
    target_role_id: Mapped[str | None] = mapped_column(String(64))  # görev devrinde alıcı
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str | None] = mapped_column(String(32))
    occurred_at: Mapped[datetime] = _created()
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    progress: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    artifact_refs: Mapped[list[Any]] = mapped_column(JSONB, nullable=False,
                                                     server_default=text("'[]'::jsonb"))
    cost_delta: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error_code: Mapped[str | None] = mapped_column(String(64))
    mode: Mapped[str] = mapped_column(String(16), nullable=False, server_default="live")


class Worker(Base):
    """Ajan sürecinin (worker) son kalp atışı. 15 saniyeden eskiyse süreç kapalı sayılır."""

    __tablename__ = "workers"
    __table_args__ = (CheckConstraint(_in("status", ("idle", "busy", "stopped")),
                                      name="ck_workers_status"),)

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    pid: Mapped[int | None] = mapped_column(Integer)
    current_job_id: Mapped[str | None] = mapped_column(String(64))
    last_seen_at: Mapped[datetime] = _created()


class HealthRun(Base):
    """Bir kategorinin veri sağlığı taraması (Veri Uzmanı)."""

    __tablename__ = "health_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    rules_version: Mapped[str] = mapped_column(String(64), nullable=False)
    split_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                    server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = _created()


class QualityIssue(Base):
    """needs §16.1 QualityIssue. Karantina bir kayıttır; ham dosya taşınmaz veya silinmez."""

    __tablename__ = "quality_issues"
    __table_args__ = (
        CheckConstraint(_in("severity", ("info", "warning", "blocking")),
                        name="ck_quality_issues_severity"),
        CheckConstraint(_in("disposition", ("flagged", "quarantined", "accepted")),
                        name="ck_quality_issues_disposition"),
        Index("ix_quality_issues_run", "run_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("health_runs.id"), nullable=False)
    image_path: Mapped[str] = mapped_column(Text, nullable=False)
    partition: Mapped[str] = mapped_column(String(16), nullable=False)
    issue_type: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    disposition: Mapped[str] = mapped_column(String(16), nullable=False)
    measurement: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                        server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = _created()


class DatasetVersion(Base):
    """Türetilmiş veri sürümü (ör. bozulma uygulanmış geliştirme görüntüleri) ve lineage'ı."""

    __tablename__ = "dataset_versions"
    __table_args__ = (UniqueConstraint("kind", "source_sha256", "code_version",
                                       name="uq_dataset_versions"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("dataset_versions.id"))
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    params: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                   server_default=text("'{}'::jsonb"))
    code_version: Mapped[str] = mapped_column(String(128), nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = _created()


CAMPAIGN_STATUSES = ("queued", "running", "paused", "completed", "failed", "stopped")
CANDIDATE_DECISIONS = ("accepted", "rejected", "failed", "skipped")


class Campaign(Base):
    """Bir seçicinin (B0/B1/B6) bir koşul ve seed için yürüttüğü deney kampanyası."""

    __tablename__ = "campaigns"
    __table_args__ = (CheckConstraint(_in("status", CAMPAIGN_STATUSES),
                                      name="ck_campaigns_status"),
                      Index("ix_campaigns_protocol", "protocol_id"))

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    policy: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    condition: Mapped[str] = mapped_column(String(32), nullable=False)
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="queued")
    job_id: Mapped[str | None] = mapped_column(ForeignKey("jobs.id"))
    session_id: Mapped[str | None] = mapped_column(ForeignKey("sessions.id"))
    protocol_id: Mapped[str | None] = mapped_column(String(64))  # ön kayıtlı matrisin parçası
    baseline: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                     server_default=text("'{}'::jsonb"))
    incumbent: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                      server_default=text("'{}'::jsonb"))
    plan: Mapped[list[Any]] = mapped_column(JSONB, nullable=False,
                                            server_default=text("'[]'::jsonb"))
    spent: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                  server_default=text("'{}'::jsonb"))
    stop_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = _created()


class CampaignCandidate(Base):
    __tablename__ = "campaign_candidates"
    __table_args__ = (
        UniqueConstraint("campaign_id", "step_index", name="uq_campaign_candidates_step"),
        CheckConstraint(_in("decision", CANDIDATE_DECISIONS),
                        name="ck_campaign_candidates_decision"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id"), nullable=False)
    step_index: Mapped[int] = mapped_column(Integer, nullable=False)
    action_id: Mapped[str] = mapped_column(String(64), nullable=False)
    family: Mapped[str] = mapped_column(String(16), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    auroc: Mapped[float | None] = mapped_column(Float)
    clean_auroc: Mapped[float | None] = mapped_column(Float)
    delta: Mapped[float | None] = mapped_column(Float)
    cost: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                 server_default=text("'{}'::jsonb"))
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = _created()


class AgentMessageRow(Base):
    """needs §10.2 mesaj sözleşmesi. ``gate``: şema/izin kapısının kararı (DEC-005)."""

    __tablename__ = "agent_messages"
    __table_args__ = (
        UniqueConstraint("job_id", "step", name="uq_agent_messages_job_step"),
        CheckConstraint(_in("gate", MESSAGE_GATES), name="ck_agent_messages_gate"),
        Index("ix_agent_messages_trace", "trace_id"),
    )

    message_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False)
    job_id: Mapped[str | None] = mapped_column(ForeignKey("jobs.id"))
    case_id: Mapped[str | None] = mapped_column(ForeignKey("cases.id"))
    experiment_id: Mapped[str | None] = mapped_column(String(64))
    step: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False)
    body: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                 server_default=text("'{}'::jsonb"))
    gate: Mapped[str] = mapped_column(String(16), nullable=False)
    gate_notes: Mapped[list[Any]] = mapped_column(JSONB, nullable=False,
                                                  server_default=text("'[]'::jsonb"))
    created_at: Mapped[datetime] = _created()


BANK_CANDIDATE_STATUSES = ("pending", "approved", "declined", "applied", "failed")


class BankCandidate(Base):
    """Geri besleme döngüsü (DEC-018 §2): insanın "aslında sağlam" dediği görüntü.

    İkinci bir insan onayından sonra banka güncelleme işi onu bellek bankasına ekler.
    """

    __tablename__ = "bank_candidates"
    __table_args__ = (
        CheckConstraint(_in("status", BANK_CANDIDATE_STATUSES), name="ck_bank_candidates_status"),
        UniqueConstraint("case_id", name="uq_bank_candidates_case"),
        Index("ix_bank_candidates_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"),
                                         nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    image_path: Mapped[str] = mapped_column(Text, nullable=False)
    partition: Mapped[str | None] = mapped_column(String(32))
    score: Mapped[float | None] = mapped_column(Float)
    threshold: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="pending")
    note: Mapped[str | None] = mapped_column(Text)
    result: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                   server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = _created()
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class HumanReview(Base):
    """İnsan Onay Masası kararı (DEC-005 Karar 4)."""

    __tablename__ = "human_reviews"
    __table_args__ = (
        CheckConstraint(_in("decision", REVIEW_DECISIONS), name="ck_human_reviews_decision"),
        Index("ix_human_reviews_case", "case_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), nullable=False)
    prediction_id: Mapped[str | None] = mapped_column(ForeignKey("predictions.id"))
    decision: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    reviewer: Mapped[str] = mapped_column(String(64), nullable=False,
                                          server_default="ürün sahibi")
    created_at: Mapped[datetime] = _created()


class Confirmation(Base):
    """``dev_confirm`` üzerinde tek seferlik doğrulama (DEC-007 Karar 5)."""

    __tablename__ = "confirmations"
    __table_args__ = (CheckConstraint(_in("kind", ("baseline", "campaign")),
                                      name="ck_confirmations_kind"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    confirm_key: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    protocol_id: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    campaign_id: Mapped[str | None] = mapped_column(ForeignKey("campaigns.id"))
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    condition: Mapped[str] = mapped_column(String(32), nullable=False)
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                   server_default=text("'{}'::jsonb"))
    result: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                   server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = _created()


class FinalRun(Base):
    """Final test değerlendirmesi: dondurulmuş paket başına en fazla bir kayıt (DEC-008)."""

    __tablename__ = "final_runs"
    __table_args__ = (CheckConstraint(_in("status", ("running", "completed", "failed")),
                                      name="ck_final_runs_status"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    package_id: Mapped[str] = mapped_column(String(64), nullable=False)
    package_sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    results: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False,
                                                    server_default=text("'{}'::jsonb"))
    started_at: Mapped[datetime] = _created()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ContextCacheRow(Base):
    """Bağlam önbelleği (CAG, DEC-011 §5): dizin sürümü + sorgu → getirilen pasajlar."""

    __tablename__ = "context_cache"
    __table_args__ = (Index("ix_context_cache_version", "index_version"),)

    cache_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    index_version: Mapped[str] = mapped_column(String(96), nullable=False)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    results: Mapped[list[Any]] = mapped_column(JSONB, nullable=False,
                                               server_default=text("'[]'::jsonb"))
    hits: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = _created()
    last_hit_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
