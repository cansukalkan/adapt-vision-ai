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
