"""Ajan sözleşmeleri (needs §10, §10.2, §16.1 AgentDecision, §17; ADR-011 §2, §6, §7).

LLM önerir; izin, bütçe ve split kapıları kodda uygulanır (needs §10). Mesajlar şemalı alanlar
taşır; yürütme kararı serbest metinden değil bu alanlardan üretilir (needs §10.2). İmza ve yetki
tokenı alanları PB-49'da (S5) doldurulur; burada yalnız sözleşmeleri tanımlanır.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import Field, NonNegativeFloat, NonNegativeInt, StringConstraints, model_validator

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.policy import check_vector

Capability = Annotated[str, StringConstraints(pattern=r"^[a-z]+(\.[a-z_]+)+$")]
RoleId = Literal["supervisor", "data_reliability", "vision_analysis", "failure_analysis",
                 "planner", "evidence_research", "maintenance_support", "judge", "dbade",
                 "runner", "single_agent"]
Tier = Literal["reasoning", "light", "none"]
TaskState = Literal["submitted", "working", "input_required", "completed", "failed", "rejected",
                    "canceled"]
MessageKind = Literal["request", "result", "proposal", "event"]
LLMStatus = Literal["ok", "schema_retry_ok", "fallback", "rule_fallback", "abstained"]

TERMINAL_STATES = frozenset({"completed", "failed", "rejected", "canceled"})
TASK_TRANSITIONS: dict[str, frozenset[str]] = {
    "submitted": frozenset({"working", "rejected", "canceled"}),
    "working": frozenset({"input_required", "completed", "failed", "canceled"}),
    "input_required": frozenset({"working", "failed", "canceled"}),
    **{state: frozenset() for state in TERMINAL_STATES},
}


class AgentCard(DomainModel):
    id: Identifier
    role: RoleId
    version: str = Field(min_length=1)
    tier: Tier
    capabilities: tuple[Capability, ...] = Field(min_length=1)
    input_schema: str = Field(min_length=1)
    output_schema: str = Field(min_length=1)
    public_key: str | None = None  # Ed25519, PB-49 (S5)

    @model_validator(mode="after")
    def _unique(self) -> AgentCard:
        if len(set(self.capabilities)) != len(self.capabilities):
            raise ValueError("yetenek etiketleri tekrarsız olmalı")
        return self


class AgentTask(DomainModel):
    task_id: Identifier
    parent_task_id: Identifier | None = None
    case_id: Identifier
    sender: Identifier
    recipient: Identifier
    capability: Capability
    state: TaskState = "submitted"
    state_version: NonNegativeInt = 0
    created_at: UtcDatetime
    updated_at: UtcDatetime
    result_ref: str | None = None
    error: str | None = None


class A2AEnvelope(DomainModel):
    message_id: Identifier
    trace_id: Identifier
    case_id: Identifier
    task_id: Identifier | None = None
    sender: Identifier
    recipient: Identifier
    role: RoleId
    kind: MessageKind
    evidence_ids: tuple[Identifier, ...] = ()
    tool_result_ids: tuple[Identifier, ...] = ()
    hypotheses: tuple[str, ...] = ()
    proposed_action: dict[str, Any] | None = None
    uncertainties: tuple[str, ...] = ()
    cost_estimate: dict[str, float] = Field(default_factory=dict)
    state_version: NonNegativeInt | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    signature: str | None = None
    sent_at: UtcDatetime

    @model_validator(mode="after")
    def _consistent(self) -> A2AEnvelope:
        check_vector(self.cost_estimate, positive=False)
        if self.kind == "proposal" and self.state_version is None:
            raise ValueError("öneri, dayandığı durum sürümünü taşımalı (ADR-011 §2)")
        return self


class ToolCall(DomainModel):
    call_id: Identifier
    tool: Identifier
    arguments: dict[str, Any] = Field(default_factory=dict)
    caller: Identifier
    task_id: Identifier | None = None
    capability_token: str | None = None  # PB-49: Supervisor'ın verdiği EdDSA JWT


class ToolResult(DomainModel):
    call_id: Identifier
    tool: Identifier
    ok: bool
    data: dict[str, Any] | None = None
    error: dict[str, Any] | None = None
    duration_seconds: NonNegativeFloat

    @model_validator(mode="after")
    def _ok_xor_error(self) -> ToolResult:
        if self.ok == (self.error is not None):
            raise ValueError("başarılı sonuç hata taşımaz; başarısız sonuç hata taşımalı")
        return self


class LLMUsage(DomainModel):
    input_tokens: NonNegativeInt
    output_tokens: NonNegativeInt
    cache_read_tokens: NonNegativeInt = 0
    cache_write_tokens: NonNegativeInt = 0

    @classmethod
    def zero(cls) -> LLMUsage:
        return cls(input_tokens=0, output_tokens=0)

    @property
    def virtual_input_tokens(self) -> int:
        """Önbelleksiz eşdeğer giriş: bütçe bunu düşer (needs §11.4, ADR-011 §5)."""
        return self.input_tokens + self.cache_read_tokens + self.cache_write_tokens

    def plus(self, other: LLMUsage) -> LLMUsage:
        return LLMUsage(input_tokens=self.input_tokens + other.input_tokens,
                        output_tokens=self.output_tokens + other.output_tokens,
                        cache_read_tokens=self.cache_read_tokens + other.cache_read_tokens,
                        cache_write_tokens=self.cache_write_tokens + other.cache_write_tokens)


class LLMCallRecord(DomainModel):
    call_id: Identifier
    trace_id: Identifier
    role: RoleId
    prompt_id: Identifier
    prompt_version: str
    prompt_sha256: Sha256
    models_tried: tuple[str, ...]
    model_used: str | None
    status: LLMStatus
    attempts: NonNegativeInt
    usage: LLMUsage
    latency_seconds: NonNegativeFloat
    errors: tuple[str, ...] = ()
    response_sha256: Sha256 | None = None
    started_at: UtcDatetime


class CapabilityToken(DomainModel):
    token_id: Identifier
    issuer: Identifier
    subject: Identifier
    tools: tuple[Identifier, ...] = Field(min_length=1)
    case_id: Identifier
    expires_at: UtcDatetime
    max_llm_tokens: NonNegativeInt | None = None


class AgentDecision(DomainModel):
    id: Identifier
    trace_id: Identifier
    case_id: Identifier
    role: RoleId
    agent_id: Identifier
    activated: bool
    reason: str
    alternatives: tuple[str, ...] = ()
    input_refs: tuple[str, ...] = ()
    output: dict[str, Any] = Field(default_factory=dict)
    llm_call_id: Identifier | None = None
    tool_call_ids: tuple[Identifier, ...] = ()
    costs: dict[str, float] = Field(default_factory=dict)
    decided_at: UtcDatetime

    @model_validator(mode="after")
    def _costs(self) -> AgentDecision:
        check_vector(self.costs, positive=False)
        return self
