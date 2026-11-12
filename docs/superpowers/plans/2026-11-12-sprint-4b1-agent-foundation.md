# Sprint 4B1 — Ajan Temeli Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ajanların ortak temelini kurmak. Sözleşmeler, sürümlü prompt kaydı, model yönlendirici, LLM istemcileri ve geçidi (zincir, şema düzeltmesi, token bütçesi, kural fallback), sürümlü vaka durumu ve görev panosu (A2A), TAG yönlendirmesi ve izinli mesaj hattı.

**Architecture:**
- **Sözleşmeler:** `domain/agents.py` (ADR-011 §6).
- **`agents/` paketi:**
  - `prompts.py`: prompt kaydı;
  - `models.py`: kademe → model zinciri;
  - `llm.py`: `AnthropicClient`, `ReplayClient`, `LLMError`;
  - `gateway.py`: `LLMGateway`;
  - `state.py`: `CaseState`, `TaskBoard`;
  - `routing.py`: TAG;
  - `bus.py`: `AgentRegistry`, `MessageBus`.
- **İletim:** süreç içi ve eşzamanlı (ADR-011 §9 InProcess). İmza doğrulaması için `verifier` kancası bırakılır; PB-49 (S5) onu doldurur.
- **Sınırlar:** LLM hiçbir kapıyı geçemez. Bütçe `BudgetLedger` (S4A) ile token anahtarlarında uygulanır.

**Tech Stack:** Python 3.12, Pydantic 2, `anthropic` 2.8 (opsiyonel extra `agents`; testler anahtarsız `ReplayClient` ve sahte istemcilerle koşar), `string.Template`, pytest, ruff (≤ 100).

**Spec:**
- [ADR-011](../../decisions/ADR-011-agent-infrastructure.md) §2, §3, §6, §8, §9
- [ADR-009](../../decisions/ADR-009-llm-provider-profile.md), [ADR-005](../../decisions/ADR-005-llm-adapter.md)
- needs §10, §10.1, §10.2, §11.2, §17, §20
- Tasarım spec'i §2 (bağımlılık yönü)

## Global Constraints

- Her komuttan önce: `export UV_PROJECT_ENVIRONMENT="C:/Users/cansu/.venvs/adapt-vision" VIRTUAL_ENV=`.
- API anahtarı yalnız ortam değişkeninden (veya `ant auth login` profilinden) okunur. Hiçbir loga, kayda veya hata mesajına girmez (NFR-09). Hata mesajlarında yalnız sınıf adı ve durum kodu bulunur.
- Final test verisi ve metrikleri hiçbir prompta girmez (ADR-009 §4).
- Model kimlikleri yalnız `configs/agents/models.json` içindedir:
  - reasoning: `claude-opus-5-5` → `claude-sonnet-5-5`;
  - light: `claude-sonnet-5-5` → `claude-haiku-5-5`.
- Sistem metni değişken içermez; sabit önektir ve prompt önbelleğine işaretlenir.
- Token bütçesinde giriş, önbellek okuma ve yazma dahil sanal giriştir (needs §11.4).
- Rol aktivasyon sınırı vaka başına 6'dır (needs §10.1).
- Domain modelleri `DomainModel` tabanlıdır; şema değişirse `uv run python scripts/export_schemas.py` (DoD 4).
- Kod blokları `<!-- file: yol -->` işaretinin ardından dosyanın **tam** içeriğidir.

## File Structure

| Dosya | Sorumluluk |
|---|---|
| `src/adapt_vision/domain/agents.py` | `AgentCard`, `AgentTask`, `A2AEnvelope`, `ToolCall`, `ToolResult`, `LLMUsage`, `LLMCallRecord`, `CapabilityToken`, `AgentDecision`, `TASK_TRANSITIONS` |
| `src/adapt_vision/domain/errors.py` | `PERMISSION_DENIED`, `STALE_STATE` kodları |
| `src/adapt_vision/agents/prompts.py` | `PromptTemplate`, `PromptRegistry` |
| `src/adapt_vision/agents/models.py` | `ModelsConfig`, `Route`, `ModelRouter` |
| `configs/agents/models.json` | Kademe → model zinciri, effort, çıktı sınırı |
| `src/adapt_vision/agents/llm.py` | `LLMErrorKind`, `LLMError`, `LLMResponse`, `LLMClient`, `AnthropicClient`, `ReplayClient` |
| `src/adapt_vision/agents/gateway.py` | `estimate_tokens`, `LLMOutcome`, `LLMGateway` |
| `src/adapt_vision/agents/state.py` | `WRITABLE`, `CaseState`, `TaskBoard` |
| `src/adapt_vision/agents/routing.py` | `CAPABILITIES`, `SIGNALS`, `CaseFacts`, `derive_signals`, `TagGraphSpec`, `Activation`, `TagGraph` |
| `configs/agents/tag_graph_v1.json` | Sinyal → yetenek, izinli kenarlar, her zaman aktif roller |
| `src/adapt_vision/agents/bus.py` | `AgentRegistry`, `envelope`, `MessageBus` |

---

### Task 1: Ajan sözleşmeleri ve hata kodları

**Files:**
- Create: `src/adapt_vision/domain/agents.py`
- Modify: `src/adapt_vision/domain/errors.py` (iki kod), `src/adapt_vision/contracts.py` (8 model), `tests/unit/test_domain_base.py` (hata kodu izlenebilirlik testi: needs §17 ∪ ADR-011 kaynaklarıyla)
- Test: `tests/unit/test_agent_contracts.py`

**Interfaces:**
- Produces:
  - `Capability`, `RoleId`, `Tier`, `TaskState`, `MessageKind`, `LLMStatus`
  - `TASK_TRANSITIONS: dict[str, frozenset[str]]`, `TERMINAL_STATES`
  - Modeller: `AgentCard`, `AgentTask`, `A2AEnvelope`, `ToolCall`, `ToolResult`, `LLMCallRecord`, `CapabilityToken`, `AgentDecision`
  - `LLMUsage` ve metotları: `.virtual_input_tokens`, `.plus(other)`, `LLMUsage.zero()`
  - `ErrorCode.PERMISSION_DENIED`, `ErrorCode.STALE_STATE`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_agent_contracts.py -->
```python
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.domain.agents import (
    TASK_TRANSITIONS,
    A2AEnvelope,
    AgentCard,
    AgentTask,
    LLMCallRecord,
    LLMUsage,
    ToolResult,
)
from adapt_vision.domain.errors import ErrorCode

AT = datetime(2026, 11, 12, tzinfo=UTC)
ENV = {"message_id": "m1", "trace_id": "t1", "case_id": "c1", "sender": "supervisor.v1",
       "recipient": "data_reliability.v1", "role": "supervisor", "kind": "request",
       "cost_estimate": {"llm_input_tokens": 100.0}, "sent_at": AT}


def _card(**kw):
    base = {"id": "data_reliability.v1", "role": "data_reliability", "version": "1",
            "tier": "none", "capabilities": ("quality.drift",), "input_schema": "case_facts",
            "output_schema": "quality_finding"}
    return AgentCard(**{**base, **kw})


def test_agent_card_requires_controlled_capability_tags():
    """ADR-011 §8: etiketler kontrollü biçimde (aile.yetenek), tekrarsız."""
    assert _card().capabilities == ("quality.drift",)
    for bad in (("Quality",), ("quality",), ("quality.drift", "quality.drift"), ()):
        with pytest.raises(ValidationError):
            _card(capabilities=bad)


def test_envelope_carries_needs_10_2_fields_and_checks_costs():
    """needs §10.2: mesaj zarfı; maliyet tahmini bütçe anahtarlarıyla; öneri sürüm taşır."""
    env = A2AEnvelope(**ENV)
    assert env.evidence_ids == () and env.proposed_action is None and env.signature is None
    with pytest.raises(ValidationError):
        A2AEnvelope(**{**ENV, "cost_estimate": {"tokens": 1.0}})
    with pytest.raises(ValidationError):
        A2AEnvelope(**{**ENV, "kind": "proposal"})
    A2AEnvelope(**{**ENV, "kind": "proposal", "state_version": 0})


def test_task_transitions_follow_a2a_lifecycle():
    """ADR-011 §2: submitted → working → (input_required) → terminal."""
    assert TASK_TRANSITIONS["submitted"] == {"working", "rejected", "canceled"}
    assert all(not TASK_TRANSITIONS[s] for s in ("completed", "failed", "rejected", "canceled"))
    task = AgentTask(task_id="task_c1_1", case_id="c1", sender="a", recipient="b",
                     capability="quality.drift", created_at=AT, updated_at=AT)
    assert task.state == "submitted" and task.state_version == 0


def test_tool_result_is_ok_xor_error_and_usage_counts_virtual_input():
    """needs §17 araç sonucu; needs §11.4: önbellek okuma/yazma da giriş tokenıdır."""
    ToolResult(call_id="x", tool="validate_dataset", ok=True, data={}, duration_seconds=0.1)
    with pytest.raises(ValidationError):
        ToolResult(call_id="x", tool="t", ok=True, error={"code": "X"}, duration_seconds=0)
    with pytest.raises(ValidationError):
        ToolResult(call_id="x", tool="t", ok=False, duration_seconds=0)
    u = LLMUsage(input_tokens=10, output_tokens=5, cache_read_tokens=100, cache_write_tokens=7)
    assert u.virtual_input_tokens == 117 and LLMUsage.zero().plus(u) == u


def test_llm_call_record_and_new_error_codes():
    LLMCallRecord(call_id="llm_1", trace_id="t1", role="planner", prompt_id="planner.propose",
                  prompt_version="v1", prompt_sha256="a" * 64, models_tried=("claude-opus-5-5",),
                  model_used="claude-opus-5-5", status="ok", attempts=1, usage=LLMUsage.zero(),
                  latency_seconds=0.5, started_at=AT)
    assert ErrorCode.PERMISSION_DENIED.value == "PERMISSION_DENIED"
    assert ErrorCode.STALE_STATE.value == "STALE_STATE"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_agent_contracts.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.domain.agents`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/domain/agents.py -->
```python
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
                 "runner"]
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
```

`src/adapt_vision/domain/errors.py` içinde `ErrorCode`'a ekle:

```python
    PERMISSION_DENIED = "PERMISSION_DENIED"
    STALE_STATE = "STALE_STATE"
```

`src/adapt_vision/contracts.py` içinde import ve kayıt:

```python
from adapt_vision.domain.agents import (
    A2AEnvelope,
    AgentCard,
    AgentDecision,
    AgentTask,
    CapabilityToken,
    LLMCallRecord,
    ToolCall,
    ToolResult,
)
...
    "agent_card": AgentCard,
    "agent_task": AgentTask,
    "a2a_envelope": A2AEnvelope,
    "tool_call": ToolCall,
    "tool_result": ToolResult,
    "llm_call_record": LLMCallRecord,
    "capability_token": CapabilityToken,
    "agent_decision": AgentDecision,
```

- [ ] **Step 4: Run tests, export schemas**

Run: `uv run pytest tests/unit/test_agent_contracts.py -q && uv run python scripts/export_schemas.py && uv run pytest tests/contracts -q`
Expected: PASS; 8 yeni şema.

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/domain/agents.py src/adapt_vision/domain/errors.py src/adapt_vision/contracts.py schemas tests/unit/test_agent_contracts.py
git commit -m "feat(domain): ajan sözleşmeleri ve A2A görev yaşam döngüsü (PB-45, ADR-011 §6)"
```

---

### Task 2: Sürümlü prompt kaydı

**Files:**
- Create: `src/adapt_vision/agents/__init__.py`, `src/adapt_vision/agents/prompts.py`
- Test: `tests/unit/test_prompts.py`

**Interfaces:**
- Consumes: `RoleId` (Task 1), `sha256_json`
- Produces:
  - `PromptTemplate(prompt_id, version, role, system, user)` ve özellikleri: `.variables`, `.render(vars) -> str`
  - `PromptRegistry(root, pins=None)` ve metotları: `.versions(id)`, `.get(id, version=None)`, `.sha256(p)`, `.manifest() -> dict[str, str]`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_prompts.py -->
```python
import json

import pytest
from pydantic import ValidationError

from adapt_vision.agents.prompts import PromptRegistry, PromptTemplate

PID = "data_reliability.summary"


def _write(root, version, *, user="Kalite: $quality", prompt_id=PID, file_version=None):
    path = root / prompt_id / f"{file_version or version}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"prompt_id": prompt_id, "version": version,
                                "role": "data_reliability", "system": "Sen bir veri ajanısın.",
                                "user": user}), encoding="utf-8")


def test_registry_picks_latest_or_pinned_version_and_hashes(tmp_path):
    """ADR-011 §3 / needs §12.4: sürümlü promptlar; dondurmada sürüm ve hash kaydı."""
    _write(tmp_path, "v1")
    _write(tmp_path, "v2", user="Kalite ($target): $quality")
    _write(tmp_path, "v10", user="Hedef $target; kalite $quality")
    reg = PromptRegistry(tmp_path)
    assert reg.versions(PID) == ["v1", "v2", "v10"] and reg.get(PID).version == "v10"
    assert PromptRegistry(tmp_path, pins={PID: "v1"}).get(PID).version == "v1"
    manifest = reg.manifest()
    assert set(manifest) == {f"{PID}@v1", f"{PID}@v2", f"{PID}@v10"}
    assert len(set(manifest.values())) == 3 and all(len(h) == 64 for h in manifest.values())
    with pytest.raises(KeyError):
        reg.get("yok.prompt")


def test_render_requires_exact_variables_and_keeps_json_braces(tmp_path):
    _write(tmp_path, "v1")
    p = PromptRegistry(tmp_path).get(PID)
    assert p.variables == {"quality"}
    assert p.render({"quality": '{"status": "drift"}'}) == 'Kalite: {"status": "drift"}'
    with pytest.raises(ValueError):
        p.render({})
    with pytest.raises(ValueError):
        p.render({"quality": "x", "extra": "y"})


def test_system_text_is_a_static_cache_prefix_and_file_names_must_match(tmp_path):
    """ADR-011 §5: sistem metni değişken içermez (önbellek öneki)."""
    with pytest.raises(ValidationError):
        PromptTemplate(prompt_id=PID, version="v1", role="judge", system="Merhaba $ad",
                       user="x")
    _write(tmp_path, "v2", file_version="v1")
    with pytest.raises(ValueError):
        PromptRegistry(tmp_path)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_prompts.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/agents/__init__.py -->
```python
"""Ajan katmanı (needs §10; ADR-002, ADR-005, ADR-009, ADR-011)."""
```

<!-- file: src/adapt_vision/agents/prompts.py -->
```python
"""Sürümlü prompt kaydı (ADR-005, ADR-011 §3; needs §12.4 dondurma).

Dosya düzeni `<kök>/<prompt_id>/<sürüm>.json` şeklindedir. Sistem metni değişken içermez: prompt
önbelleğine giren sabit önektir (ADR-011 §5). Kullanıcı şablonu `string.Template` (`$ad`)
kullanır; JSON içindeki süslü parantezler güvenlidir. Eksik veya fazla değişken hatadır.
Protokol dondurmasında `manifest()` ile her sürümün SHA-256'sı kaydedilir.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from string import Template
from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from adapt_vision.domain.agents import RoleId
from adapt_vision.domain.base import DomainModel, Identifier
from adapt_vision.storage.hashing import sha256_json

Version = Annotated[str, StringConstraints(pattern=r"^v[1-9][0-9]*$")]


class PromptTemplate(DomainModel):
    prompt_id: Identifier
    version: Version
    role: RoleId
    system: str = Field(min_length=1)
    user: str = Field(min_length=1)

    @model_validator(mode="after")
    def _templates(self) -> PromptTemplate:
        if Template(self.system).get_identifiers():
            raise ValueError("sistem metni değişken içeremez (önbellek öneki, ADR-011 §5)")
        if not Template(self.user).is_valid():
            raise ValueError("geçersiz kullanıcı şablonu")
        return self

    @property
    def variables(self) -> frozenset[str]:
        return frozenset(Template(self.user).get_identifiers())

    def render(self, variables: Mapping[str, str]) -> str:
        given = set(variables)
        if given != self.variables:
            raise ValueError(f"{self.prompt_id}@{self.version}: eksik "
                             f"{sorted(self.variables - given)}, fazla "
                             f"{sorted(given - self.variables)}")
        return Template(self.user).substitute({k: str(v) for k, v in variables.items()})


class PromptRegistry:
    def __init__(self, root: Path, pins: Mapping[str, str] | None = None) -> None:
        self._items: dict[tuple[str, str], PromptTemplate] = {}
        for path in sorted(root.glob("*/*.json")):
            prompt = PromptTemplate.model_validate_json(path.read_text(encoding="utf-8"))
            if (prompt.prompt_id, prompt.version) != (path.parent.name, path.stem):
                raise ValueError(f"{path}: dosya adı prompt kimliği/sürümüyle uyuşmuyor")
            self._items[(prompt.prompt_id, prompt.version)] = prompt
        self.pins = dict(pins or {})

    def versions(self, prompt_id: str) -> list[str]:
        found = [v for (pid, v) in self._items if pid == prompt_id]
        return sorted(found, key=lambda v: int(v[1:]))

    def get(self, prompt_id: str, version: str | None = None) -> PromptTemplate:
        known = self.versions(prompt_id)
        chosen = version or self.pins.get(prompt_id) or (known[-1] if known else None)
        if chosen is None or (prompt_id, chosen) not in self._items:
            raise KeyError(f"prompt yok: {prompt_id}@{chosen}")
        return self._items[(prompt_id, chosen)]

    @staticmethod
    def sha256(prompt: PromptTemplate) -> str:
        return sha256_json(prompt.model_dump(mode="json"))

    def manifest(self) -> dict[str, str]:
        return {f"{pid}@{v}": self.sha256(p) for (pid, v), p in sorted(self._items.items())}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_prompts.py -q`
Expected: PASS (3 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents tests/unit/test_prompts.py
git commit -m "feat(agents): sürümlü prompt kaydı, sabit sistem öneki (PB-26)"
```

---

### Task 3: Model yönlendirici

**Files:**
- Create: `src/adapt_vision/agents/models.py`, `configs/agents/models.json`
- Modify: `pyproject.toml` (`[project.optional-dependencies] agents = ["anthropic>=1.0"]`; S4B1 öncesinde `uv add --optional agents` ile eklendi)
- Test: `tests/unit/test_model_router.py`

**Interfaces:**
- Consumes: `Tier` (Task 1)
- Produces:
  - `LLMTier`, `Effort`
  - `ModelsConfig(version, tiers, effort, max_output_tokens, server_side_fallback)`
  - `Route(tier, models, effort, max_output_tokens)`
  - `ModelRouter(config)` ve metotları: `.load(path)`, `.route(tier) -> Route`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_model_router.py -->
```python
import pytest
from pydantic import ValidationError

from adapt_vision.agents.models import ModelRouter, ModelsConfig
from tests.fixtures.experiments import ROOT

BASE = {"version": "t", "tiers": {"reasoning": ["a", "b"], "light": ["b"]},
        "effort": {"reasoning": "medium", "light": "low"},
        "max_output_tokens": {"reasoning": 100, "light": 50}}


def test_repo_config_routes_tiers_to_model_chains():
    """ADR-009 §2 kademeler; ADR-011 §3 sıralı model zinciri."""
    router = ModelRouter.load(ROOT / "configs" / "agents" / "models.json")
    reasoning = router.route("reasoning")
    assert reasoning.models == ("claude-opus-5-5", "claude-sonnet-5-5")
    assert router.route("light").models == ("claude-sonnet-5-5", "claude-haiku-5-5")
    assert router.route("light").effort == "low" and router.config.server_side_fallback
    with pytest.raises(ValueError):
        router.route("none")


@pytest.mark.parametrize("patch", [
    {"tiers": {"reasoning": ["a"]}},
    {"tiers": {"reasoning": ["a", "a"], "light": ["b"]}},
    {"effort": {"reasoning": "extreme", "light": "low"}},
])
def test_config_requires_complete_valid_tiers(patch):
    with pytest.raises(ValidationError):
        ModelsConfig.model_validate({**BASE, **patch})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_model_router.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.models`

- [ ] **Step 3: Write minimal implementation**

<!-- file: configs/agents/models.json -->
```json
{
  "version": "models_v1",
  "tiers": {
    "reasoning": ["claude-opus-5-5", "claude-sonnet-5-5"],
    "light": ["claude-sonnet-5-5", "claude-haiku-5-5"]
  },
  "effort": {"reasoning": "medium", "light": "low"},
  "max_output_tokens": {"reasoning": 8000, "light": 2000},
  "server_side_fallback": true
}
```

<!-- file: src/adapt_vision/agents/models.py -->
```python
"""Model yönlendirme: rol kademesi → sıralı model zinciri (ADR-009 §2–3, ADR-011 §3).

Model kimlikleri yalnız `configs/agents/models.json` içindedir; domain ve politika kodu sağlayıcıyı
bilmez. Deney boyunca zincir değişmez; değişirse yeni protokol sürümü gerekir (ADR-009 §3).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import Field, PositiveInt, model_validator

from adapt_vision.domain.agents import Tier
from adapt_vision.domain.base import DomainModel

LLMTier = Literal["reasoning", "light"]
Effort = Literal["low", "medium", "high", "xhigh", "max"]
_TIERS = ("reasoning", "light")


class ModelsConfig(DomainModel):
    version: str = Field(min_length=1)
    tiers: dict[LLMTier, tuple[str, ...]]
    effort: dict[LLMTier, Effort]
    max_output_tokens: dict[LLMTier, PositiveInt]
    server_side_fallback: bool = True

    @model_validator(mode="after")
    def _complete(self) -> ModelsConfig:
        tables = {"tiers": self.tiers, "effort": self.effort,
                  "max_output_tokens": self.max_output_tokens}
        for name, table in tables.items():
            missing = sorted(set(_TIERS) - set(table))
            if missing:
                raise ValueError(f"{name}: eksik kademe {missing}")
        for tier, models in self.tiers.items():
            if not models or len(set(models)) != len(models):
                raise ValueError(f"{tier}: boş veya tekrarlı model zinciri")
        return self


@dataclass(frozen=True)
class Route:
    tier: LLMTier
    models: tuple[str, ...]
    effort: Effort
    max_output_tokens: int


class ModelRouter:
    def __init__(self, config: ModelsConfig) -> None:
        self.config = config

    @classmethod
    def load(cls, path: Path) -> ModelRouter:
        return cls(ModelsConfig.model_validate_json(path.read_text(encoding="utf-8")))

    def route(self, tier: Tier) -> Route:
        if tier not in _TIERS:
            raise ValueError(f"'{tier}' kademesi LLM kullanmaz (ADR-009 §2)")
        c = self.config
        return Route(tier, c.tiers[tier], c.effort[tier], c.max_output_tokens[tier])
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_model_router.py -q`
Expected: PASS (4 test)

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml uv.lock src/adapt_vision/agents/models.py configs/agents/models.json tests/unit/test_model_router.py
git commit -m "feat(agents): kademe → model zinciri yönlendirici, models_v1 (PB-26, ADR-009)"
```

---

### Task 4: LLM istemcileri

**Files:**
- Create: `src/adapt_vision/agents/llm.py`
- Test: `tests/unit/test_llm_clients.py`

**Interfaces:**
- Consumes: `LLMUsage` (Task 1), `json_bytes`, `replace_bytes_atomic`, `sha256_json`
- Produces:
  - `FALLBACK_BETA = "server-side-fallback-2026-07-01"`
  - `LLMErrorKind{TRANSIENT, REFUSAL, FATAL}`, `LLMError(kind, message)`
  - `LLMResponse(text, usage, model, stop_reason)`
  - `LLMClient` protokolü: `complete(*, model, system, user, schema, max_tokens, effort)`
  - `AnthropicClient(client=None, *, server_side_fallback=True, timeout=120.0)`
  - `ReplayClient(root, inner=None)` ve `.key(**request)`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_llm_clients.py -->
```python
from types import SimpleNamespace

import pytest

from adapt_vision.agents.llm import (
    FALLBACK_BETA,
    AnthropicClient,
    LLMError,
    LLMErrorKind,
    LLMResponse,
    ReplayClient,
)
from adapt_vision.domain.agents import LLMUsage

anthropic = pytest.importorskip("anthropic")
httpx2 = pytest.importorskip("httpx2")

REQ = {"model": "claude-opus-5-5", "system": "Sabit sistem.", "user": "Soru",
       "schema": {"type": "object", "properties": {}, "additionalProperties": False},
       "max_tokens": 100, "effort": "medium"}


def _resp(text='{"a": 1}', stop="end_turn", model="claude-opus-5-5"):
    usage = SimpleNamespace(input_tokens=10, output_tokens=5, cache_read_input_tokens=3,
                            cache_creation_input_tokens=None)
    return SimpleNamespace(content=[SimpleNamespace(type="thinking", thinking=""),
                                    SimpleNamespace(type="text", text=text)],
                           stop_reason=stop, model=model, usage=usage,
                           stop_details=SimpleNamespace(category="cyber"))


class FakeSDK:
    def __init__(self, behaviour):
        self.behaviour, self.calls = behaviour, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.behaviour, Exception):
            raise self.behaviour
        return self.behaviour


def _status_error(cls, code):
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("hata", response=httpx2.Response(code, request=request), body=None)


def test_request_shape_caches_system_and_binds_json_schema():
    """ADR-011 §3/§5: sabit sistem öneki önbellekte; çıktı JSON şemasına bağlı; yedek beta."""
    sdk = FakeSDK(_resp())
    out = AnthropicClient(sdk).complete(**REQ)
    call = sdk.calls[0]
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert call["output_config"] == {"effort": "medium",
                                     "format": {"type": "json_schema", "schema": REQ["schema"]}}
    assert call["betas"] == [FALLBACK_BETA] and call["fallbacks"] == "default"
    assert out.text == '{"a": 1}' and out.model == "claude-opus-5-5"
    assert out.usage == LLMUsage(input_tokens=10, output_tokens=5, cache_read_tokens=3)
    plain = FakeSDK(_resp())
    AnthropicClient(plain, server_side_fallback=False).complete(**REQ)
    assert "betas" not in plain.calls[0] and "fallbacks" not in plain.calls[0]


@pytest.mark.parametrize(("behaviour", "kind"), [
    (_resp(stop="refusal"), LLMErrorKind.REFUSAL),
    (lambda: _status_error(anthropic.RateLimitError, 429), LLMErrorKind.TRANSIENT),
    (lambda: _status_error(anthropic.InternalServerError, 500), LLMErrorKind.TRANSIENT),
    (lambda: _status_error(anthropic.BadRequestError, 400), LLMErrorKind.FATAL),
    (lambda: anthropic.APIConnectionError(request=httpx2.Request("POST", "https://x")),
     LLMErrorKind.TRANSIENT),
])
def test_errors_map_to_retry_classes_without_leaking_bodies(behaviour, kind):
    """ADR-011 §3: geçici / red / kalıcı ayrımı; NFR-09: mesajda gövde ya da anahtar yok."""
    sdk = FakeSDK(behaviour() if callable(behaviour) else behaviour)
    with pytest.raises(LLMError) as err:
        AnthropicClient(sdk).complete(**REQ)
    assert err.value.kind is kind and "hata" not in err.value.message


class CountingClient:
    def __init__(self):
        self.calls = 0

    def complete(self, **request):
        self.calls += 1
        return LLMResponse('{"a": 1}', LLMUsage(input_tokens=4, output_tokens=2),
                           request["model"], "end_turn")


def test_replay_records_once_then_replays_without_inner(tmp_path):
    """R12: kayıtlı yanıtla yeniden üretim; kayıt yoksa sessizce çağrı yapılmaz."""
    inner = CountingClient()
    first = ReplayClient(tmp_path, inner).complete(**REQ)
    again = ReplayClient(tmp_path).complete(**REQ)
    assert inner.calls == 1 and again == first
    with pytest.raises(LLMError) as err:
        ReplayClient(tmp_path).complete(**{**REQ, "user": "başka soru"})
    assert err.value.kind is LLMErrorKind.FATAL
    assert ReplayClient.key(**REQ) != ReplayClient.key(**{**REQ, "schema": {}})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_llm_clients.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.llm`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/agents/llm.py -->
```python
"""LLM istemcileri (ADR-005, ADR-009, ADR-011 §3).

`LLMClient` tek bir yapılandırılmış çağrı yapar. Zincir, şema düzeltmesi ve bütçe
`gateway.LLMGateway` içindedir. `AnthropicClient` resmi SDK'yı kullanır:
- sabit sistem öneki prompt önbelleğine işaretlenir;
- çıktı `output_config.format` ile JSON şemasına bağlanır;
- geçici hatada SDK bir kez (geri çekilmeyle) yeniden dener;
- sunucu tarafı yedek (`fallbacks="default"`) açıksa, reddedilen istek sunucuda başka modelde
  yeniden koşar ve yanıtın `model` alanı kaydedilir.

Hata mesajları yalnız sınıf adı ve durum kodu taşır (NFR-09). `ReplayClient` yanıtları içerik
anahtarıyla saklar ve yeniden oynatır (R12: yeniden üretim, testler, API kesintisi).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from adapt_vision.domain.agents import LLMUsage
from adapt_vision.storage.atomic import json_bytes, replace_bytes_atomic
from adapt_vision.storage.hashing import sha256_json

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class LLMErrorKind(StrEnum):
    TRANSIENT = "transient"
    REFUSAL = "refusal"
    FATAL = "fatal"


class LLMError(Exception):
    def __init__(self, kind: LLMErrorKind, message: str) -> None:
        super().__init__(f"{kind.value}: {message}")
        self.kind = kind
        self.message = message


@dataclass(frozen=True)
class LLMResponse:
    text: str
    usage: LLMUsage
    model: str
    stop_reason: str


class LLMClient(Protocol):
    def complete(self, *, model: str, system: str, user: str, schema: Mapping[str, Any],
                 max_tokens: int, effort: str) -> LLMResponse: ...


class AnthropicClient:
    def __init__(self, client: Any = None, *, server_side_fallback: bool = True,
                 timeout: float = 120.0) -> None:
        if client is None:
            import anthropic

            client = anthropic.Anthropic(max_retries=1, timeout=timeout)
        self._client = client
        self.server_side_fallback = server_side_fallback

    def complete(self, *, model: str, system: str, user: str, schema: Mapping[str, Any],
                 max_tokens: int, effort: str) -> LLMResponse:
        import anthropic

        kwargs: dict[str, Any] = {
            "model": model, "max_tokens": max_tokens,
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": user}],
            "output_config": {"effort": effort,
                              "format": {"type": "json_schema", "schema": dict(schema)}},
        }
        try:
            if self.server_side_fallback:
                resp = self._client.beta.messages.create(betas=[FALLBACK_BETA],
                                                         fallbacks="default", **kwargs)
            else:
                resp = self._client.messages.create(**kwargs)
        except (anthropic.RateLimitError, anthropic.APIConnectionError) as exc:
            raise LLMError(LLMErrorKind.TRANSIENT, type(exc).__name__) from exc
        except anthropic.APIStatusError as exc:
            kind = LLMErrorKind.TRANSIENT if exc.status_code >= 500 else LLMErrorKind.FATAL
            raise LLMError(kind, f"{type(exc).__name__} {exc.status_code}") from exc
        if resp.stop_reason == "refusal":
            details = getattr(resp, "stop_details", None)
            raise LLMError(LLMErrorKind.REFUSAL, f"kategori={getattr(details, 'category', None)}")
        text = "".join(block.text for block in resp.content if block.type == "text")
        u = resp.usage
        usage = LLMUsage(input_tokens=u.input_tokens, output_tokens=u.output_tokens,
                         cache_read_tokens=getattr(u, "cache_read_input_tokens", None) or 0,
                         cache_write_tokens=getattr(u, "cache_creation_input_tokens", None) or 0)
        return LLMResponse(text, usage, str(resp.model), str(resp.stop_reason))


class ReplayClient:
    def __init__(self, root: Path, inner: LLMClient | None = None) -> None:
        self.root = root
        self.inner = inner

    @staticmethod
    def key(**request: Any) -> str:
        return sha256_json(request)

    def complete(self, *, model: str, system: str, user: str, schema: Mapping[str, Any],
                 max_tokens: int, effort: str) -> LLMResponse:
        request = {"model": model, "system": system, "user": user, "schema": dict(schema),
                   "max_tokens": max_tokens, "effort": effort}
        path = self.root / f"{self.key(**request)}.json"
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            return LLMResponse(saved["text"], LLMUsage.model_validate(saved["usage"]),
                               saved["model"], saved["stop_reason"])
        if self.inner is None:
            raise LLMError(LLMErrorKind.FATAL, f"kayıtlı yanıt yok: {path.name}")
        resp = self.inner.complete(**request)
        replace_bytes_atomic(path, json_bytes({
            "request": request, "text": resp.text, "usage": resp.usage.model_dump(mode="json"),
            "model": resp.model, "stop_reason": resp.stop_reason}))
        return resp
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_llm_clients.py -q`
Expected: PASS (7 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents/llm.py tests/unit/test_llm_clients.py
git commit -m "feat(agents): Anthropic ve replay LLM istemcileri, hata sınıflandırması (PB-26)"
```

---

### Task 5: LLM geçidi

**Files:**
- Create: `src/adapt_vision/agents/gateway.py`
- Test: `tests/unit/test_llm_gateway.py`

**Interfaces:**
- Consumes:
  - `LLMClient`, `LLMError` (Task 4)
  - `ModelRouter` (Task 3)
  - `PromptRegistry` (Task 2)
  - `BudgetLedger` (S4A)
  - `EventLog`, `make_event`
  - `LLMCallRecord`, `LLMUsage` (Task 1)
- Produces:
  - `estimate_tokens(*parts) -> int`
  - `LLMOutcome(output, record)`
  - `LLMGateway(client, router, prompts, *, log=None, clock=None)` ve metodu: `.call(*, role, tier, prompt_id, variables, schema, trace_id, ledger=None, fallback=None) -> LLMOutcome`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_llm_gateway.py -->
```python
import json
from datetime import UTC, datetime

import pytest
from pydantic import BaseModel, ConfigDict, Field

from adapt_vision.agents.gateway import LLMGateway, estimate_tokens
from adapt_vision.agents.llm import LLMError, LLMErrorKind, LLMResponse
from adapt_vision.agents.models import ModelRouter, ModelsConfig
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.domain.agents import LLMUsage
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.storage.events import EventLog

AT = datetime(2026, 11, 12, tzinfo=UTC)
ROUTER = ModelRouter(ModelsConfig(
    version="t", tiers={"reasoning": ("m1", "m2"), "light": ("m2",)},
    effort={"reasoning": "medium", "light": "low"},
    max_output_tokens={"reasoning": 100, "light": 50}))


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str
    severity: int = Field(ge=1, le=3)


def ok(severity=2, model="m1"):
    return LLMResponse(json.dumps({"summary": "ok", "severity": severity}),
                       LLMUsage(input_tokens=10, output_tokens=5, cache_read_tokens=20), model,
                       "end_turn")


class Scripted:
    def __init__(self, script):
        self.script = {m: list(items) for m, items in script.items()}
        self.calls = []

    def complete(self, *, model, system, user, schema, max_tokens, effort):
        self.calls.append((model, user))
        item = self.script[model].pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def prompts(tmp_path):
    path = tmp_path / "prompts" / "failure.explain" / "v1.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"prompt_id": "failure.explain", "version": "v1",
                                "role": "failure_analysis", "system": "Sabit sistem.",
                                "user": "Profil: $profile"}), encoding="utf-8")
    return PromptRegistry(tmp_path / "prompts")


def call(gw, **kw):
    base = {"role": "failure_analysis", "tier": "reasoning", "prompt_id": "failure.explain",
            "variables": {"profile": "{}"}, "schema": Finding, "trace_id": "t1"}
    return gw.call(**{**base, **kw})


def test_primary_success_is_recorded_and_logged(prompts, tmp_path):
    """ADR-011 §3 / ADR-009 §5: model, prompt sürümü/hash'i, token ve süre kaydı."""
    log = EventLog(tmp_path / "llm.jsonl")
    out = call(LLMGateway(Scripted({"m1": [ok()]}), ROUTER, prompts, log=log, clock=lambda: AT))
    assert out.output == Finding(summary="ok", severity=2)
    r = out.record
    assert r.status == "ok" and r.model_used == "m1" and r.models_tried == ("m1",)
    assert r.prompt_version == "v1" and len(r.prompt_sha256) == 64 and r.attempts == 1
    assert r.usage.virtual_input_tokens == 30 and r.started_at == AT
    assert [e.event_type for e in log.read_all()] == ["llm.call"]


def test_schema_error_gets_one_correction_on_same_model(prompts):
    """needs §10.1: şema hatasında bir düzeltme denemesi."""
    client = Scripted({"m1": [ok(severity=9), ok()]})
    out = call(LLMGateway(client, ROUTER, prompts))
    assert out.record.status == "schema_retry_ok" and out.record.attempts == 2
    assert "şemaya uymadı" in client.calls[1][1]


def test_refusal_or_transient_moves_to_next_model(prompts):
    """ADR-011 §3: red/geçici hata → sonraki model; sapma `fallback` olarak kaydedilir."""
    for error in (LLMError(LLMErrorKind.REFUSAL, "kategori=cyber"),
                  LLMError(LLMErrorKind.TRANSIENT, "RateLimitError")):
        out = call(LLMGateway(Scripted({"m1": [error], "m2": [ok(model="m2")]}), ROUTER,
                              prompts))
        assert out.record.status == "fallback" and out.record.models_tried == ("m1", "m2")
        assert out.record.model_used == "m2" and out.record.errors


def test_server_side_fallback_model_is_recorded_as_deviation(prompts):
    out = call(LLMGateway(Scripted({"m1": [ok(model="m1-yedek")]}), ROUTER, prompts))
    assert out.record.status == "fallback" and out.record.model_used == "m1-yedek"


def test_exhausted_chain_uses_rule_fallback_or_abstains(prompts):
    """ADR-005: kural tabanlı fallback zorunlu; yoksa çekimserlik."""
    fail = LLMError(LLMErrorKind.FATAL, "BadRequestError 400")
    rule = Finding(summary="kural", severity=1)
    out = call(LLMGateway(Scripted({"m1": [fail], "m2": [fail]}), ROUTER, prompts),
               fallback=lambda: rule)
    assert out.output == rule and out.record.status == "rule_fallback"
    assert out.record.model_used is None
    out = call(LLMGateway(Scripted({"m1": [fail], "m2": [fail]}), ROUTER, prompts))
    assert out.output is None and out.record.status == "abstained"


def test_token_budget_gate_and_virtual_input_accounting(prompts):
    """needs §11.2: token bütçesi çağrıdan önce; needs §11.4: önbellek okumaları da harcanır."""
    tight = BudgetLedger({"llm_input_tokens": 5.0})
    client = Scripted({"m1": [ok()]})
    out = call(LLMGateway(client, ROUTER, prompts), ledger=tight,
               fallback=lambda: Finding(summary="kural", severity=1))
    assert client.calls == [] and out.record.status == "rule_fallback"
    assert "BUDGET_EXCEEDED" in out.record.errors
    ledger = BudgetLedger({"llm_input_tokens": 1e6, "llm_output_tokens": 1e6})
    call(LLMGateway(Scripted({"m1": [ok()]}), ROUTER, prompts), ledger=ledger)
    assert ledger.spent["llm_input_tokens"] == 30 and ledger.spent["llm_output_tokens"] == 5
    assert estimate_tokens("abcd", "ef") == 3
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_llm_gateway.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.gateway`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/agents/gateway.py -->
```python
"""LLM geçidi: model zinciri, şema düzeltmesi, token bütçesi, kural tabanlı fallback.

ADR-011 §3'teki sıra şöyledir:
- geçici hata: SDK içinde bir tekrar, ardından sonraki model;
- şema hatası: aynı modelde bir düzeltme denemesi, ardından sonraki model;
- red: sonraki model;
- zincir biterse kural tabanlı fallback; o da yoksa çekimserlik (needs §10.1).

Her çağrı `LLMCallRecord` olarak kaydedilir. Token bütçesi çağrıdan önce rezerve edilir; gerçek
kullanım önbellek okuma/yazma dahil sanal giriş tokenıyla uzlaştırılır (needs §11.4). Yanıtı
alınamayan çağrının maliyeti bilinmez ve 0 yazılır; hata `errors` alanında kalır.
"""

from __future__ import annotations

import json
import math
import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from pydantic import BaseModel, ValidationError

from adapt_vision.agents.llm import LLMClient, LLMError
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry, PromptTemplate
from adapt_vision.domain.agents import LLMCallRecord, LLMStatus, LLMUsage, RoleId, Tier
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.storage.events import EventLog, make_event
from adapt_vision.storage.hashing import sha256_bytes

SCHEMA_FIX = "\n\nÖnceki yanıt şemaya uymadı ({error}). Yalnız şemaya uyan JSON döndür."
CHARS_PER_TOKEN = 2.0  # muhafazakâr rezerv tahmini; gerçek sayım yanıttan gelir


def estimate_tokens(*parts: str) -> int:
    return math.ceil(sum(len(p) for p in parts) / CHARS_PER_TOKEN)


def _short(exc: Exception) -> str:
    return str(exc).splitlines()[0][:300]


@dataclass(frozen=True)
class LLMOutcome:
    output: BaseModel | None
    record: LLMCallRecord


@dataclass
class _Attempt:
    tried: list[str]
    errors: list[str]
    usage: LLMUsage
    attempts: int = 0


class LLMGateway:
    def __init__(self, client: LLMClient, router: ModelRouter, prompts: PromptRegistry, *,
                 log: EventLog | None = None,
                 clock: Callable[[], datetime] | None = None) -> None:
        self.client, self.router, self.prompts, self.log = client, router, prompts, log
        self._now = clock or (lambda: datetime.now(UTC))

    def call(self, *, role: RoleId, tier: Tier, prompt_id: str, variables: Mapping[str, str],
             schema: type[BaseModel], trace_id: str, ledger: BudgetLedger | None = None,
             fallback: Callable[[], BaseModel] | None = None) -> LLMOutcome:
        prompt = self.prompts.get(prompt_id)
        user = prompt.render(variables)
        route = self.router.route(tier)
        json_schema = schema.model_json_schema()
        schema_text = json.dumps(json_schema, sort_keys=True)
        started, t0 = self._now(), time.perf_counter()
        state = _Attempt(tried=[], errors=[], usage=LLMUsage.zero())
        for index, model in enumerate(route.models):
            state.tried.append(model)
            message, fixed = user, False
            while True:
                reserve = {"llm_input_tokens": float(estimate_tokens(prompt.system, message,
                                                                     schema_text)),
                           "llm_output_tokens": float(route.max_output_tokens)}
                if ledger is not None and not ledger.fits(reserve):
                    state.errors.append("BUDGET_EXCEEDED")
                    return self._fallback(prompt, role, trace_id, state, started, t0, fallback)
                reservation = ledger.reserve(reserve) if ledger is not None else None
                state.attempts += 1
                try:
                    resp = self.client.complete(model=model, system=prompt.system, user=message,
                                                schema=json_schema,
                                                max_tokens=route.max_output_tokens,
                                                effort=route.effort)
                except LLMError as exc:
                    if ledger is not None and reservation is not None:
                        ledger.settle(reservation, {})
                    state.errors.append(f"{model}: {exc}")
                    break
                state.usage = state.usage.plus(resp.usage)
                if ledger is not None and reservation is not None:
                    ledger.settle(reservation, {
                        "llm_input_tokens": float(resp.usage.virtual_input_tokens),
                        "llm_output_tokens": float(resp.usage.output_tokens)})
                try:
                    parsed = schema.model_validate_json(resp.text)
                except ValidationError as exc:
                    state.errors.append(f"{model}: şema")
                    if fixed:
                        break
                    fixed = True
                    message = user + SCHEMA_FIX.format(error=_short(exc))
                    continue
                status: LLMStatus = "ok"
                if index > 0 or resp.model != route.models[0]:
                    status = "fallback"
                elif fixed:
                    status = "schema_retry_ok"
                return self._finish(prompt, role, trace_id, state, started, t0, parsed, status,
                                    resp.model, sha256_bytes(resp.text.encode("utf-8")))
        return self._fallback(prompt, role, trace_id, state, started, t0, fallback)

    def _fallback(self, prompt: PromptTemplate, role: RoleId, trace_id: str, state: _Attempt,
                  started: datetime, t0: float,
                  fallback: Callable[[], BaseModel] | None) -> LLMOutcome:
        if fallback is not None:
            return self._finish(prompt, role, trace_id, state, started, t0, fallback(),
                                "rule_fallback", None, None)
        return self._finish(prompt, role, trace_id, state, started, t0, None, "abstained",
                            None, None)

    def _finish(self, prompt: PromptTemplate, role: RoleId, trace_id: str, state: _Attempt,
                started: datetime, t0: float, output: BaseModel | None, status: LLMStatus,
                model_used: str | None, response_sha256: str | None) -> LLMOutcome:
        record = LLMCallRecord(
            call_id=f"llm_{uuid.uuid4().hex}", trace_id=trace_id, role=role,
            prompt_id=prompt.prompt_id, prompt_version=prompt.version,
            prompt_sha256=self.prompts.sha256(prompt), models_tried=tuple(state.tried),
            model_used=model_used, status=status, attempts=state.attempts, usage=state.usage,
            latency_seconds=time.perf_counter() - t0, errors=tuple(state.errors),
            response_sha256=response_sha256, started_at=started)
        if self.log is not None:
            self.log.append(make_event("llm.call", trace_id, record.call_id, attributes={
                "role": role, "status": status, "model_used": model_used,
                "prompt": f"{prompt.prompt_id}@{prompt.version}", "attempts": state.attempts,
                "input_tokens": state.usage.virtual_input_tokens,
                "output_tokens": state.usage.output_tokens}))
        return LLMOutcome(output, record)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_llm_gateway.py -q`
Expected: PASS (6 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents/gateway.py tests/unit/test_llm_gateway.py
git commit -m "feat(agents): LLM geçidi: model zinciri, şema düzeltmesi, token bütçesi, fallback (PB-26)"
```

---

### Task 6: Sürümlü vaka durumu ve görev panosu

**Files:**
- Create: `src/adapt_vision/agents/state.py`
- Test: `tests/unit/test_case_state.py`

**Interfaces:**
- Consumes: `A2AEnvelope`, `AgentTask`, `TASK_TRANSITIONS` (Task 1), `AdaptError`, `ErrorCode`
- Produces:
  - `WRITABLE: dict[RoleId, frozenset[str]]`
  - `CaseState(case_id)` ve üyeleri: `.version`, `.get(key, default=None)`, `.snapshot()`, `.apply(envelope) -> int`
  - `TaskBoard(clock=None)` ve metotları: `.create(...)`, `.transition(task_id, state, *, result_ref=None, error=None)`, `.handoff(task_id, *, to, capability)`, `.get(id)`, `.children(id)`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_case_state.py -->
```python
from datetime import UTC, datetime

import pytest

from adapt_vision.agents.state import CaseState, TaskBoard
from adapt_vision.domain.agents import A2AEnvelope
from adapt_vision.domain.errors import AdaptError, ErrorCode

AT = datetime(2026, 11, 12, tzinfo=UTC)


def proposal(role, version, patch, sender=None):
    return A2AEnvelope(message_id=f"m{version}", trace_id="t1", case_id="c1",
                       sender=sender or f"{role}.v1", recipient="supervisor.v1", role=role,
                       kind="proposal", state_version=version, payload={"patch": patch},
                       sent_at=AT)


def test_case_state_applies_versioned_proposals_with_role_permissions():
    """ADR-011 §2: ajan durumu doğrudan değiştirmez, öneri gönderir; sürüm eşleşmezse bayat."""
    st = CaseState("c1")
    env = proposal("data_reliability", 0, {"quality_findings": {"status": "drift"}})
    assert st.apply(env) == 1 and st.get("quality_findings") == {"status": "drift"}
    with pytest.raises(AdaptError) as err:
        st.apply(env)
    assert err.value.code is ErrorCode.STALE_STATE
    with pytest.raises(AdaptError) as err:
        st.apply(proposal("data_reliability", 1, {"verdicts": []}))
    assert err.value.code is ErrorCode.PERMISSION_DENIED
    snap = st.snapshot()
    snap["quality_findings"]["status"] = "x"
    assert st.get("quality_findings")["status"] == "drift" and st.version == 1


def test_task_board_lifecycle_and_handoff():
    """ADR-011 §2: görev aktarımı alt görevdir; üst görev girdi bekler."""
    board = TaskBoard(clock=lambda: AT)
    t = board.create(case_id="c1", sender="supervisor.v1", recipient="failure_analysis.v1",
                     capability="failure.fp_fn")
    assert t.state == "submitted" and t.task_id == "task_c1_1"
    assert board.transition(t.task_id, "working").state_version == 1
    child = board.handoff(t.task_id, to="planner.v1", capability="plan.experiment")
    assert child.parent_task_id == t.task_id and board.get(t.task_id).state == "input_required"
    board.transition(child.task_id, "working")
    done = board.transition(child.task_id, "completed", result_ref="r1")
    assert done.result_ref == "r1" and board.children(t.task_id) == [done]
    with pytest.raises(ValueError):
        board.transition(child.task_id, "working")
    with pytest.raises(ValueError):
        board.handoff(child.task_id, to="x.v1", capability="plan.experiment")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_case_state.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.state`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/agents/state.py -->
```python
"""Sürümlü vaka durumu ve görev panosu (ADR-011 §2; needs §10).

Vaka durumunun sahibi Supervisor'dır; ajanlar öneri (`kind="proposal"`) gönderir. Öneri yalnız
dayandığı sürüm güncel sürüme eşitse uygulanır (iyimser eşzamanlılık); değilse bayattır ve
yeniden istenir. Her rol yalnız kendi bölümünü yazabilir (zero trust, ADR-011 §7).
"""

from __future__ import annotations

import copy
import itertools
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from adapt_vision.domain.agents import (
    TASK_TRANSITIONS,
    A2AEnvelope,
    AgentTask,
    RoleId,
    TaskState,
)
from adapt_vision.domain.errors import AdaptError, ErrorCode

WRITABLE: dict[RoleId, frozenset[str]] = {
    "supervisor": frozenset({"plan", "activation", "status"}),
    "data_reliability": frozenset({"quality_findings"}),
    "vision_analysis": frozenset({"vision_findings"}),
    "failure_analysis": frozenset({"hypotheses"}),
    "planner": frozenset({"experiment_candidates"}),
    "evidence_research": frozenset({"evidence"}),
    "maintenance_support": frozenset({"recommendation"}),
    "judge": frozenset({"verdicts"}),
    "dbade": frozenset({"selected_action"}),
    "runner": frozenset({"experiment_results"}),
}


class CaseState:
    def __init__(self, case_id: str) -> None:
        self.case_id = case_id
        self.version = 0
        self._data: dict[str, Any] = {}

    def get(self, key: str, default: Any = None) -> Any:
        return copy.deepcopy(self._data.get(key, default))

    def snapshot(self) -> dict[str, Any]:
        return copy.deepcopy(self._data)

    def apply(self, envelope: A2AEnvelope) -> int:
        if envelope.kind != "proposal" or envelope.case_id != self.case_id:
            raise ValueError("yalnız bu vakaya ait öneri uygulanır")
        if envelope.state_version != self.version:
            raise AdaptError(ErrorCode.STALE_STATE, "öneri bayat durum sürümüne dayanıyor",
                             {"expected": self.version, "got": envelope.state_version})
        patch = envelope.payload.get("patch")
        if not isinstance(patch, dict) or not patch:
            raise ValueError("öneri boş olmayan 'patch' taşımalı")
        denied = sorted(set(patch) - WRITABLE[envelope.role])
        if denied:
            raise AdaptError(ErrorCode.PERMISSION_DENIED, f"{envelope.role} yazamaz: {denied}")
        self._data.update(copy.deepcopy(patch))
        self.version += 1
        return self.version


class TaskBoard:
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._now = clock or (lambda: datetime.now(UTC))
        self._tasks: dict[str, AgentTask] = {}
        self._counters: dict[str, itertools.count] = {}

    def create(self, *, case_id: str, sender: str, recipient: str, capability: str,
               parent_task_id: str | None = None) -> AgentTask:
        counter = self._counters.setdefault(case_id, itertools.count(1))
        now = self._now()
        task = AgentTask(task_id=f"task_{case_id}_{next(counter)}", parent_task_id=parent_task_id,
                         case_id=case_id, sender=sender, recipient=recipient,
                         capability=capability, created_at=now, updated_at=now)
        self._tasks[task.task_id] = task
        return task

    def get(self, task_id: str) -> AgentTask:
        return self._tasks[task_id]

    def transition(self, task_id: str, state: TaskState, *, result_ref: str | None = None,
                   error: str | None = None) -> AgentTask:
        task = self._tasks[task_id]
        if state not in TASK_TRANSITIONS[task.state]:
            raise ValueError(f"{task_id}: {task.state} → {state} geçişi yok")
        updated = AgentTask.model_validate({
            **task.model_dump(), "state": state, "state_version": task.state_version + 1,
            "updated_at": self._now(), "result_ref": result_ref or task.result_ref,
            "error": error or task.error})
        self._tasks[task_id] = updated
        return updated

    def handoff(self, task_id: str, *, to: str, capability: str) -> AgentTask:
        parent = self._tasks[task_id]
        if parent.state != "working":
            raise ValueError(f"{task_id}: yalnız çalışan görev aktarılabilir ({parent.state})")
        self.transition(task_id, "input_required")
        return self.create(case_id=parent.case_id, sender=parent.recipient, recipient=to,
                           capability=capability, parent_task_id=task_id)

    def children(self, task_id: str) -> list[AgentTask]:
        return [t for t in self._tasks.values() if t.parent_task_id == task_id]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_case_state.py -q`
Expected: PASS (2 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents/state.py tests/unit/test_case_state.py
git commit -m "feat(agents): sürümlü vaka durumu ve A2A görev panosu (PB-46, ADR-011 §2)"
```

---

### Task 7: TAG yönlendirmesi

**Files:**
- Create: `src/adapt_vision/agents/routing.py`, `configs/agents/tag_graph_v1.json`
- Test: `tests/unit/test_routing.py`

**Interfaces:**
- Consumes: `AgentCard`, `RoleId`, `Capability` (Task 1), `SignalStatus` (S4A)
- Produces:
  - `CAPABILITIES`, `SIGNALS`
  - `CaseFacts(quality_status, false_negatives, false_positives, claims_without_evidence, tool_conflict, report_requested)`
  - `derive_signals(facts) -> frozenset[str]`
  - `TagGraphSpec`
  - `Activation(signals, active, reasons, skipped)`
  - `TagGraph(spec)` ve metotları: `.load(path)`, `.allows(a, b)`, `.activate(signals, cards, *, static=False) -> Activation`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_routing.py -->
```python
import pytest
from pydantic import ValidationError

from adapt_vision.agents.routing import CaseFacts, TagGraph, TagGraphSpec, derive_signals
from adapt_vision.domain.agents import AgentCard
from tests.fixtures.experiments import ROOT

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
CARDS = [AgentCard(id=f"{role}.v1", role=role, version="1", tier="none", capabilities=caps,
                   input_schema="x", output_schema="y") for role, caps in [
    ("supervisor", ("orchestrate.route",)),
    ("data_reliability", ("quality.drift", "quality.profile")),
    ("vision_analysis", ("vision.heatmap", "vision.score")),
    ("failure_analysis", ("failure.fp_fn", "failure.hypothesis")),
    ("planner", ("plan.experiment",)),
    ("evidence_research", ("evidence.retrieval",)),
    ("maintenance_support", ("maintenance.priority",)),
    ("judge", ("validate.claim", "validate.schema")),
]]


def test_repo_graph_limits_roles_and_permits_only_declared_edges():
    """needs §10.1: vaka başına en fazla 6 rol; ADR-011 §8: kenarlar izinli aktarımlardır."""
    assert GRAPH.spec.max_roles == 6 and GRAPH.spec.always == ("supervisor",)
    assert GRAPH.allows("supervisor", "data_reliability")
    assert GRAPH.allows("planner", "dbade") and not GRAPH.allows("runner", "planner")


def test_signals_are_derived_deterministically_from_facts():
    """ADR-011 §8: sinyaller vaka durumundan kodla çıkarılır."""
    assert derive_signals(CaseFacts()) == {"clean_case"}
    assert derive_signals(CaseFacts(quality_status="drift", false_negatives=1)) == {
        "quality_flag", "dev_failure"}
    assert derive_signals(CaseFacts(report_requested=True)) == {"evidence_gap"}
    assert derive_signals(CaseFacts(tool_conflict=True)) == {"tool_conflict"}


def test_activation_is_dynamic_with_reasons_and_differs_by_scenario():
    """needs §10.1 / S4 çıkış kapısı: farklı senaryolarda farklı yönlendirme; gerekçe kaydı."""
    clean = GRAPH.activate(derive_signals(CaseFacts()), CARDS)
    assert clean.active == ("supervisor.v1", "vision_analysis.v1")
    assert "gerekli yetenek yok" in clean.skipped["planner.v1"]
    quality = GRAPH.activate(derive_signals(CaseFacts(quality_status="drift")), CARDS)
    assert quality.active == ("supervisor.v1", "data_reliability.v1")
    failure = GRAPH.activate(derive_signals(CaseFacts(false_negatives=2)), CARDS)
    assert failure.active == ("supervisor.v1", "failure_analysis.v1", "planner.v1")
    assert len({clean.active, quality.active, failure.active}) == 3
    assert "quality.drift" in quality.reasons["data_reliability.v1"]


def test_static_ablation_activates_everyone_up_to_role_limit():
    """needs §12.3 'dinamik routing yok' ablation'ı; sınır yine 6."""
    static = GRAPH.activate(frozenset({"clean_case"}), CARDS, static=True)
    assert len(static.active) == 6 and static.active[0] == "supervisor.v1"
    assert all("rol sınırı" in r for r in static.skipped.values()) and len(static.skipped) == 2


def test_spec_rejects_unknown_signals_and_capabilities():
    base = {"version": "t", "always": ["supervisor"], "edges": [],
            "signals": {"clean_case": ["vision.score"]}}
    TagGraphSpec.model_validate(base)
    with pytest.raises(ValidationError):
        TagGraphSpec.model_validate({**base, "signals": {"weird": ["vision.score"]}})
    with pytest.raises(ValidationError):
        TagGraphSpec.model_validate({**base, "signals": {"clean_case": ["vision.magic"]}})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_routing.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.routing`

- [ ] **Step 3: Write minimal implementation**

<!-- file: configs/agents/tag_graph_v1.json -->
```json
{
  "version": "tag_graph_v1",
  "max_roles": 6,
  "always": ["supervisor"],
  "signals": {
    "quality_flag": ["quality.drift", "quality.profile"],
    "dev_failure": ["failure.fp_fn", "failure.hypothesis", "plan.experiment"],
    "evidence_gap": ["evidence.retrieval", "validate.claim", "maintenance.priority"],
    "tool_conflict": ["validate.claim", "vision.heatmap"],
    "clean_case": ["vision.score"]
  },
  "edges": [
    ["supervisor", "data_reliability"], ["supervisor", "vision_analysis"],
    ["supervisor", "failure_analysis"], ["supervisor", "planner"],
    ["supervisor", "evidence_research"], ["supervisor", "maintenance_support"],
    ["supervisor", "judge"], ["supervisor", "dbade"],
    ["data_reliability", "supervisor"], ["vision_analysis", "supervisor"],
    ["failure_analysis", "supervisor"], ["planner", "supervisor"],
    ["evidence_research", "supervisor"], ["maintenance_support", "supervisor"],
    ["judge", "supervisor"], ["dbade", "supervisor"], ["runner", "supervisor"],
    ["vision_analysis", "failure_analysis"], ["data_reliability", "planner"],
    ["failure_analysis", "planner"], ["planner", "dbade"], ["dbade", "runner"],
    ["evidence_research", "judge"], ["maintenance_support", "judge"]
  ]
}
```

<!-- file: src/adapt_vision/agents/routing.py -->
```python
"""TAG: yetenek etiketleme ve görev dağıtım grafı (ADR-011 §8; needs §10.1, §12.3).

Etiketler kontrollü sözlükten gelir (deterministik ve denetlenebilir). Sinyaller vaka
gerçeklerinden kodla çıkarılır. Graf, her sinyalin gerektirdiği yetenekleri ve rol çiftleri
arasındaki izinli aktarımları tanımlar. Aktivasyon sırasında her rol için gerekçe, çağrılmayan
roller için de neden kaydedilir. "Dinamik routing yok" ablation'ı `static=True` ile aynı grafı
kullanır. Rol sınırı her durumda uygulanır.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import Field, NonNegativeInt, PositiveInt, model_validator

from adapt_vision.domain.agents import AgentCard, Capability, RoleId
from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.policy import SignalStatus

CAPABILITIES = (
    "orchestrate.route", "quality.drift", "quality.profile", "vision.heatmap", "vision.score",
    "failure.fp_fn", "failure.hypothesis", "plan.experiment", "evidence.retrieval",
    "validate.claim", "validate.schema", "maintenance.priority", "decide.action",
    "run.experiment",
)
SIGNALS = ("quality_flag", "dev_failure", "evidence_gap", "tool_conflict", "clean_case")


class CaseFacts(DomainModel):
    quality_status: SignalStatus | None = None
    false_negatives: NonNegativeInt = 0
    false_positives: NonNegativeInt = 0
    claims_without_evidence: NonNegativeInt = 0
    tool_conflict: bool = False
    report_requested: bool = False


def derive_signals(facts: CaseFacts) -> frozenset[str]:
    signals: set[str] = set()
    if facts.quality_status == "drift":
        signals.add("quality_flag")
    if facts.false_negatives + facts.false_positives > 0:
        signals.add("dev_failure")
    if facts.claims_without_evidence > 0 or facts.report_requested:
        signals.add("evidence_gap")
    if facts.tool_conflict:
        signals.add("tool_conflict")
    return frozenset(signals or {"clean_case"})


class TagGraphSpec(DomainModel):
    version: str = Field(min_length=1)
    max_roles: PositiveInt = 6
    always: tuple[RoleId, ...] = ()
    signals: dict[str, tuple[Capability, ...]]
    edges: tuple[tuple[RoleId, RoleId], ...] = ()

    @model_validator(mode="after")
    def _vocabulary(self) -> TagGraphSpec:
        unknown = sorted(set(self.signals) - set(SIGNALS))
        if unknown:
            raise ValueError(f"bilinmeyen sinyal: {unknown}")
        caps = {c for tags in self.signals.values() for c in tags}
        unknown = sorted(caps - set(CAPABILITIES))
        if unknown:
            raise ValueError(f"sözlük dışı yetenek: {unknown}")
        return self


@dataclass(frozen=True)
class Activation:
    signals: tuple[str, ...]
    active: tuple[str, ...]
    reasons: dict[str, str]
    skipped: dict[str, str]


class TagGraph:
    def __init__(self, spec: TagGraphSpec) -> None:
        self.spec = spec
        self._edges = frozenset(spec.edges)

    @classmethod
    def load(cls, path: Path) -> TagGraph:
        return cls(TagGraphSpec.model_validate_json(path.read_text(encoding="utf-8")))

    def allows(self, sender: RoleId, recipient: RoleId) -> bool:
        return (sender, recipient) in self._edges

    def activate(self, signals: Collection[str], cards: Sequence[AgentCard], *,
                 static: bool = False) -> Activation:
        unknown = sorted(set(signals) - set(SIGNALS))
        if unknown:
            raise ValueError(f"bilinmeyen sinyal: {unknown}")
        needed = {cap: s for s in sorted(signals) for cap in self.spec.signals.get(s, ())}
        ordered = sorted(cards, key=lambda c: c.role not in self.spec.always)
        active: list[str] = []
        reasons: dict[str, str] = {}
        skipped: dict[str, str] = {}
        for card in ordered:
            matched = [cap for cap in card.capabilities if cap in needed]
            if card.role in self.spec.always:
                reason = "her döngüde aktif"
            elif static:
                reason = "statik aktivasyon (ablation: dinamik routing yok)"
            elif matched:
                reason = "; ".join(f"sinyal {needed[c]} → yetenek {c}" for c in matched)
            else:
                skipped[card.id] = "gerekli yetenek yok"
                continue
            if len(active) >= self.spec.max_roles:
                skipped[card.id] = f"rol sınırı ({self.spec.max_roles})"
                continue
            active.append(card.id)
            reasons[card.id] = reason
        return Activation(tuple(sorted(signals)), tuple(active), reasons, skipped)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_routing.py -q`
Expected: PASS (5 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents/routing.py configs/agents/tag_graph_v1.json tests/unit/test_routing.py
git commit -m "feat(agents): TAG yetenek sözlüğü ve görev dağıtım grafı (PB-47, ADR-011 §8)"
```

---

### Task 8: Ajan kaydı ve izinli mesaj hattı

**Files:**
- Create: `src/adapt_vision/agents/bus.py`
- Test: `tests/unit/test_bus.py`
- Modify: `docs/scrum/product_backlog.md` (PB-45, PB-26, PB-46, PB-47 → done), `docs/decisions/ADR-011-agent-infrastructure.md` (uygulama notu)

**Interfaces:**
- Consumes:
  - `TagGraph`, `CAPABILITIES` (Task 7)
  - `A2AEnvelope`, `AgentCard` (Task 1)
  - `EventLog`, `make_event`, `AdaptError`
- Produces:
  - `AgentRegistry` ve metotları: `.register(card)`, `.get(id)`, `.cards()`
  - `envelope(sender, recipient, *, kind, case_id, trace_id, clock=None, **fields) -> A2AEnvelope`
  - `MessageBus(registry, graph, *, log=None, verifier=None)` ve metotları: `.send(env)`, `.receive(agent_id) -> list[A2AEnvelope]`, `.pending(agent_id) -> int`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_bus.py -->
```python
import pytest

from adapt_vision.agents.bus import AgentRegistry, MessageBus, envelope
from adapt_vision.agents.routing import TagGraph
from adapt_vision.domain.agents import AgentCard
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.storage.events import EventLog
from tests.fixtures.experiments import ROOT

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")


def card(role, caps=("orchestrate.route",)):
    return AgentCard(id=f"{role}.v1", role=role, version="1", tier="none", capabilities=caps,
                     input_schema="x", output_schema="y")


@pytest.fixture
def registry():
    reg = AgentRegistry()
    for c in (card("supervisor"), card("data_reliability", ("quality.drift",)),
              card("runner", ("run.experiment",)), card("planner", ("plan.experiment",))):
        reg.register(c)
    return reg


def test_bus_delivers_permitted_messages_and_logs(registry, tmp_path):
    """ADR-011 §2/§9: izinli kenarda doğrudan mesaj; her mesaj olay günlüğünde."""
    log = EventLog(tmp_path / "a2a.jsonl")
    bus = MessageBus(registry, GRAPH, log=log)
    bus.send(envelope(registry.get("supervisor.v1"), "data_reliability.v1", kind="request",
                      case_id="c1", trace_id="t1"))
    assert bus.pending("data_reliability.v1") == 1
    msgs = bus.receive("data_reliability.v1")
    assert len(msgs) == 1 and msgs[0].role == "supervisor" and bus.pending(
        "data_reliability.v1") == 0
    events = log.read_all()
    assert [e.event_type for e in events] == ["a2a.message"]
    assert events[0].attributes["recipient"] == "data_reliability.v1"


def _denied(fn):
    with pytest.raises(AdaptError) as err:
        fn()
    assert err.value.code is ErrorCode.PERMISSION_DENIED


def test_bus_rejects_unknown_spoofed_unpermitted_and_unverified(registry):
    """ADR-011 §7 zero trust: kimlik, rol, kenar ve imza her mesajda denetlenir."""
    bus = MessageBus(registry, GRAPH)
    sup = registry.get("supervisor.v1")
    _denied(lambda: bus.send(envelope(sup, "yok.v1", kind="request", case_id="c1",
                                      trace_id="t1")))
    spoof = envelope(registry.get("runner.v1"), "planner.v1", kind="request", case_id="c1",
                     trace_id="t1").model_copy(update={"role": "supervisor"})
    _denied(lambda: bus.send(spoof))
    _denied(lambda: bus.send(envelope(registry.get("runner.v1"), "planner.v1", kind="request",
                                      case_id="c1", trace_id="t1")))
    strict = MessageBus(registry, GRAPH, verifier=lambda env: env.signature == "ok")
    _denied(lambda: strict.send(envelope(sup, "planner.v1", kind="request", case_id="c1",
                                         trace_id="t1")))
    strict.send(envelope(sup, "planner.v1", kind="request", case_id="c1", trace_id="t1",
                         signature="ok"))


def test_registry_rejects_duplicates_and_out_of_vocabulary_capabilities():
    reg = AgentRegistry()
    reg.register(card("supervisor"))
    with pytest.raises(ValueError):
        reg.register(card("supervisor"))
    with pytest.raises(ValueError):
        reg.register(card("judge", ("validate.magic",)))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_bus.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.bus`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/agents/bus.py -->
```python
"""Ajan kaydı ve izinli mesaj hattı (ADR-011 §2, §7, §9).

Süreç içi, eşzamanlı iletim kullanılır (ADR-011 §9 InProcess); deneyler tek iş parçacığında
koşar. Her mesajda şunlar denetlenir: gönderen ve alıcı kayıtlı mı, zarftaki rol gönderenin
kartıyla aynı mı, kenar TAG grafında izinli mi, imza doğrulayıcısı (PB-49, S5) kabul ediyor mu.
Süreç içinde olmak örtük güven vermez (zero trust). Her mesaj olay günlüğüne yazılır; karar izi
ekranı bu günlükten beslenir.
"""

from __future__ import annotations

import uuid
from collections import defaultdict, deque
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from adapt_vision.agents.routing import CAPABILITIES, TagGraph
from adapt_vision.domain.agents import A2AEnvelope, AgentCard, MessageKind
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.storage.events import EventLog, make_event


class AgentRegistry:
    def __init__(self) -> None:
        self._cards: dict[str, AgentCard] = {}

    def register(self, card: AgentCard) -> None:
        if card.id in self._cards:
            raise ValueError(f"ajan zaten kayıtlı: {card.id}")
        unknown = sorted(set(card.capabilities) - set(CAPABILITIES))
        if unknown:
            raise ValueError(f"{card.id}: sözlük dışı yetenek {unknown}")
        self._cards[card.id] = card

    def get(self, agent_id: str) -> AgentCard:
        if agent_id not in self._cards:
            raise AdaptError(ErrorCode.PERMISSION_DENIED, f"kayıtsız ajan: {agent_id}")
        return self._cards[agent_id]

    def cards(self) -> list[AgentCard]:
        return list(self._cards.values())


def envelope(sender: AgentCard, recipient: str, *, kind: MessageKind, case_id: str,
             trace_id: str, clock: Callable[[], datetime] | None = None,
             **fields: Any) -> A2AEnvelope:
    now = (clock or (lambda: datetime.now(UTC)))()
    return A2AEnvelope(message_id=f"msg_{uuid.uuid4().hex}", trace_id=trace_id, case_id=case_id,
                       sender=sender.id, recipient=recipient, role=sender.role, kind=kind,
                       sent_at=now, **fields)


class MessageBus:
    def __init__(self, registry: AgentRegistry, graph: TagGraph, *, log: EventLog | None = None,
                 verifier: Callable[[A2AEnvelope], bool] | None = None) -> None:
        self.registry, self.graph, self.log, self.verifier = registry, graph, log, verifier
        self._inbox: dict[str, deque[A2AEnvelope]] = defaultdict(deque)

    def send(self, env: A2AEnvelope) -> None:
        sender = self.registry.get(env.sender)
        recipient = self.registry.get(env.recipient)
        if env.role != sender.role:
            raise AdaptError(ErrorCode.PERMISSION_DENIED,
                             f"rol uyuşmazlığı: {env.sender} kartı {sender.role}, zarf {env.role}")
        if not self.graph.allows(sender.role, recipient.role):
            raise AdaptError(ErrorCode.PERMISSION_DENIED,
                             f"izinsiz kenar: {sender.role} → {recipient.role}")
        if self.verifier is not None and not self.verifier(env):
            raise AdaptError(ErrorCode.PERMISSION_DENIED, f"imza doğrulanamadı: {env.message_id}")
        self._inbox[env.recipient].append(env)
        if self.log is not None:
            self.log.append(make_event("a2a.message", env.trace_id, env.message_id, attributes={
                "case_id": env.case_id, "sender": env.sender, "recipient": env.recipient,
                "kind": env.kind, "task_id": env.task_id, "state_version": env.state_version}))

    def receive(self, agent_id: str) -> list[A2AEnvelope]:
        inbox = self._inbox[agent_id]
        out = list(inbox)
        inbox.clear()
        return out

    def pending(self, agent_id: str) -> int:
        return len(self._inbox[agent_id])
```

- [ ] **Step 4: Run tests and the full suite**

Run: `uv run pytest tests/unit/test_bus.py -q && uv run pytest -q && uv run ruff check .`
Expected: PASS; ruff temiz.

- [ ] **Step 5: Update backlog and ADR-011**

- `product_backlog.md`: PB-45, PB-26, PB-46 ve PB-47 durumunu `done` yap.
- `ADR-011` sonuna "Uygulama notu (S4B1)" ekle:
  - yapılandırma dosyaları YAML yerine JSON (`configs/agents/*.json`; yeni bağımlılık yok);
  - süreç içi iletim deque ile eşzamanlıdır (asyncio gerekmedi);
  - geçici hatada tekrar SDK'nın geri çekilmeli tekrarıdır (`max_retries=1`); geçit ardından sonraki modele geçer;
  - sunucu tarafı red yedeği (`fallbacks="default"`) açıktır ve yanıtı veren model kaydedilir.

- [ ] **Step 6: Commit**

```bash
git add src/adapt_vision/agents/bus.py tests/unit/test_bus.py docs/scrum/product_backlog.md docs/decisions/ADR-011-agent-infrastructure.md
git commit -m "feat(agents): ajan kaydı ve zero-trust mesaj hattı (PB-46, ADR-011 §7)"
```

---

## Self-Review

**1. Kapsam:**

| Gereksinim | Task |
|---|---|
| PB-45 sözleşmeler (AgentCard, A2AEnvelope, AgentTask, ToolCall/Result, LLMCallRecord, CapabilityToken) + AgentDecision (needs §16.1) | 1 |
| PB-26 prompt registry, dondurma manifesti | 2 |
| PB-26 ModelRouter (ADR-009 kademeleri) | 3 |
| PB-26 LLM adapter, red/geçici/kalıcı sınıfları, replay (R12) | 4 |
| PB-26 zincir, şema düzeltmesi, token bütçe kapısı, kural fallback, çekimserlik | 5 |
| PB-46 görev yaşam döngüsü, aktarım, sürümlü CaseState | 6 |
| PB-47 yetenek sözlüğü, sinyaller, graf, aktivasyon gerekçesi, statik ablation, rol sınırı | 7 |
| PB-46 izinli mesaj hattı, zero-trust denetimleri, olay günlüğü | 8 |

**S4B2'ye kalanlar:** PB-48 (MCP), PB-27 (Supervisor + roller + karar izi), PB-29 (Streamlit). B1'in arayüzleri (`LLMGateway.call`, `TagGraph.activate`, `MessageBus`, `CaseState`, `TaskBoard`) bunların girdisidir.

**2. Yer tutucu taraması:** TBD/TODO yok. Var olan dosyalara (`errors.py`, `contracts.py`, `pyproject.toml`, backlog, ADR) yapılan eklemeler, yerleriyle birlikte yazıldı.

**3. Tip tutarlılığı:**
- `RoleId` aynı Literal'dir: `AgentCard`, `A2AEnvelope.role`, `WRITABLE` ve `TagGraphSpec.edges`.
- `Capability` deseni `CAPABILITIES` sözlüğüyle uyumludur; kayıt ve grafta denetlenir.
- `LLMUsage.virtual_input_tokens` → `BudgetLedger` anahtarı `llm_input_tokens`.
- `Route.models[0]`, `status=ok`'un tek koşuludur.
