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
