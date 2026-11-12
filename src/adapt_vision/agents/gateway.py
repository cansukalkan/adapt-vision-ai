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
