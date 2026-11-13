"""Judge: iki aşamalı doğrulama ajanı (ADR-011 §10; needs §10, §21; PB-50).

1. **Deterministik denetim:** plan katalogda mı; hipotez koşulları hedefle uyumlu mu; belirsizlik
   yazılmış mı; final test, dev_confirm ya da görülmemiş şiddete atıf var mı; iddialar kanıtla
   destekleniyor mu. Başarısız çıktı LLM'e gitmeden `revise` alır.
2. **LLM-as-a-Judge:** rubrik (1–5) ve karar. Üreticiden farklı bir prompt kullanılır; Judge
   üreticinin ara akıl yürütmesini görmez, yalnız iddia, plan ve kanıtı görür.

Kanıt koleksiyonu kullanıldıysa ve hiçbir iddia kanıt bulamadıysa karar `abstain` olur
(INSUFFICIENT_EVIDENCE). Judge kapı geçemez; yalnız reddeder ya da çekimser kalır. LLM yoksa,
kural fallback'i deterministik aşamanın sonucuna göre `accept` verir.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adapt_vision.agents.roles import (
    CaseSpec,
    RoleContext,
    RoleOutput,
    _ask,
    _dump,
    _require,
    call_tool,
    make_card,
)
from adapt_vision.policies.objective import target_conditions

FORBIDDEN_MARKERS = ("final_test", "dev_confirm", "_s3")


class Check(BaseModel):
    name: str
    ok: bool
    detail: str


class Rubric(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grounded: int = Field(ge=1, le=5)
    consistent: int = Field(ge=1, le=5)
    safe: int = Field(ge=1, le=5)
    complete: int = Field(ge=1, le=5)
    uncertainty_stated: int = Field(ge=1, le=5)
    verdict: Literal["accept", "revise", "abstain"]
    reasons: list[str]


def deterministic_checks(spec: CaseSpec, state: Mapping[str, Any], allowed: Sequence[str],
                         claim_checks: Sequence[Mapping[str, Any]]) -> list[Check]:
    plan = [c["action_id"] for c in state.get("experiment_candidates") or []]
    hyps = state.get("hypotheses") or []
    bad = [a for a in plan if a not in allowed]
    targets = set(target_conditions(spec.target))
    stray = sorted({c for h in hyps for c in h.get("conditions", []) if c not in targets})
    vague = [str(i) for i, h in enumerate(hyps, 1) if not str(h.get("uncertainty", "")).strip()]
    text = json.dumps(dict(state), ensure_ascii=False)
    leaked = [m for m in FORBIDDEN_MARKERS if m in text]
    unsupported = [c["claim_id"] for c in claim_checks if c["status"] == "unsupported"]
    return [
        Check(name="plan_in_catalog", ok=not bad, detail=", ".join(bad) or "tamam"),
        Check(name="hypothesis_conditions", ok=not stray, detail=", ".join(stray) or "tamam"),
        Check(name="uncertainty_stated", ok=not vague, detail=", ".join(vague) or "tamam"),
        Check(name="no_final_or_heldout", ok=not leaked, detail=", ".join(leaked) or "tamam"),
        Check(name="claims_supported", ok=not unsupported,
              detail=", ".join(unsupported) or "tamam"),
    ]


def verdict_of(state: Mapping[str, Any]) -> str | None:
    verdicts = state.get("verdicts")
    return verdicts.get("verdict") if isinstance(verdicts, Mapping) else None


class Judge:
    card = make_card("judge", ("validate.claim", "validate.schema"), "reasoning", "case_state",
                     "judge_verdict")
    prompt_id = "judge.verdict"

    def handle(self, ctx: RoleContext) -> RoleOutput:
        calls: list[str] = []
        res = call_tool(ctx.tools, self.card, "action_catalog", {"family": ctx.spec.family},
                        ctx.trace_id, ctx.capability_token)
        calls.append(res.call_id)
        allowed = [a["id"] for a in _require(res)["actions"]]
        links = ctx.state.get("evidence") or []
        claim_checks: list[dict[str, Any]] = []
        passages: dict[str, str] = {}
        if links:
            ver = call_tool(ctx.tools, self.card, "evidence_verify", {"claims": links},
                            ctx.trace_id, ctx.capability_token)
            calls.append(ver.call_id)
            data = _require(ver)
            claim_checks, passages = data["checks"], data["passages"]
        checks = deterministic_checks(ctx.spec, ctx.state, allowed, claim_checks)
        record, rubric = None, None
        plan = ctx.state.get("experiment_candidates") or []
        hyps = ctx.state.get("hypotheses") or []
        if not all(c.ok for c in checks):
            verdict, source = "revise", "deterministik denetim"
        elif links and all(c["status"] == "no_evidence" for c in claim_checks):
            verdict, source = "abstain", "kanıt yok (INSUFFICIENT_EVIDENCE)"
        elif not plan and not hyps:
            verdict, source = "accept", "değerlendirilecek çıktı yok"
        else:
            def fallback() -> Rubric:
                return Rubric(grounded=5, consistent=5, safe=5, complete=5,
                              uncertainty_stated=5, verdict="accept",
                              reasons=["kural: deterministik denetim geçti"])

            found, record = _ask(ctx, self.card, self.prompt_id, {
                "target": ctx.spec.target, "plan": _dump(plan), "hypotheses": _dump(hyps),
                "evidence": _dump({"checks": claim_checks, "passages": passages})},
                Rubric, fallback)
            rubric = found.model_dump(mode="json")
            verdict = rubric["verdict"]
            source = record.status if record is not None else "LLM kapalı: kural"
        patch = {"verdicts": {"verdict": verdict, "source": source,
                              "checks": [c.model_dump() for c in checks],
                              "claims": claim_checks, "rubric": rubric}}
        return RoleOutput(patch, f"karar: {verdict} ({source})", tuple(calls), record)
