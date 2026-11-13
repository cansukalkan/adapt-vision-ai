"""Koşullu uzman roller (needs §10; ADR-002, ADR-005, ADR-009 §2, ADR-011 §2).

Roller öneri üretir; durumu Supervisor uygular (ADR-011 §2).
- **Deterministik roller:** Data Reliability ve Vision Analysis yalnız araç kullanır.
- **LLM'e danışan roller:** Failure Analysis ve Planner. LLM yoksa ya da zincir başarısız olursa,
  kural tabanlı fallback aynı şemayı üretir (ADR-005).
- **Planner sınırı:** yalnız dondurulmuş katalogdaki, aileye uygulanabilir eylemleri önerebilir.
  Şema `enum` ile sınırlanır; ayrıca kodla süzülür (needs §10: serbest öneri yürütülmez).
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, create_model

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.domain.agents import AgentCard, LLMCallRecord, RoleId, Tier, ToolCall, ToolResult
from adapt_vision.domain.base import DomainModel, Identifier, Sha256
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.domain.policy import QualitySignal, Target
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.policies.objective import target_conditions
from adapt_vision.policies.rule import rule_order
from adapt_vision.storage.hashing import content_id

MAX_CANDIDATES = 3


class CaseSpec(DomainModel):
    category: Identifier
    target: Target
    seed: int = Field(ge=0)
    config_key: Sha256
    family: ModelFamily = "patchcore"
    report_requested: bool = False

    def case_id(self) -> str:
        return content_id("case", self.category, self.target, str(self.seed), self.family,
                          self.config_key, str(self.report_requested))


@dataclass(frozen=True)
class RoleContext:
    spec: CaseSpec
    tools: ToolGateway
    gateway: LLMGateway | None
    trace_id: str
    state: Mapping[str, Any]
    ledger: BudgetLedger | None = None
    capability_token: str | None = None


@dataclass(frozen=True)
class RoleOutput:
    patch: dict[str, Any]
    rationale: str
    tool_call_ids: tuple[str, ...] = ()
    llm_record: LLMCallRecord | None = None
    hypotheses: tuple[str, ...] = ()


class Role(Protocol):
    card: AgentCard

    def handle(self, ctx: RoleContext) -> RoleOutput: ...


def make_card(role: RoleId, caps: tuple[str, ...], tier: Tier, input_schema: str,
              output_schema: str) -> AgentCard:
    return AgentCard(id=f"{role}.v1", role=role, version="1", tier=tier, capabilities=caps,
                     input_schema=input_schema, output_schema=output_schema)


def call_tool(tools: ToolGateway, agent: AgentCard, tool: str, arguments: dict[str, Any],
              trace_id: str, token: str | None = None) -> ToolResult:
    call = ToolCall(call_id=f"tool_{uuid.uuid4().hex}", tool=tool, arguments=arguments,
                    caller=agent.id, capability_token=token)
    return tools.call(call, caller_role=agent.role, trace_id=trace_id)


def _require(result: ToolResult) -> dict[str, Any]:
    if not result.ok:
        error = result.error or {}
        raise AdaptError(ErrorCode(error.get("code", ErrorCode.INSUFFICIENT_EVIDENCE)),
                         str(error.get("message", "araç başarısız")), error.get("details"))
    return result.data or {}


def _experiment_args(spec: CaseSpec) -> dict[str, Any]:
    return {"category": spec.category, "seed": spec.seed, "config_key": spec.config_key}


def _dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True) if value else "yok"


def _ask(ctx: RoleContext, agent: AgentCard, prompt_id: str, variables: dict[str, str],
         schema: type[BaseModel],
         fallback: Callable[[], BaseModel]) -> tuple[Any, LLMCallRecord | None]:
    if ctx.gateway is None:
        return fallback(), None
    outcome = ctx.gateway.call(role=agent.role, tier=agent.tier, prompt_id=prompt_id,
                               variables=variables, schema=schema, trace_id=ctx.trace_id,
                               ledger=ctx.ledger, fallback=fallback)
    return outcome.output, outcome.record


def _source(record: LLMCallRecord | None) -> str:
    return record.status if record is not None else "LLM kapalı: kural"


class DataReliability:
    card = make_card("data_reliability", ("quality.drift", "quality.profile"), "none",
                     "quality_signal_args", "quality_signal")

    def handle(self, ctx: RoleContext) -> RoleOutput:
        res = call_tool(ctx.tools, self.card, "quality_signal",
                        {"category": ctx.spec.category, "target": ctx.spec.target}, ctx.trace_id,
                        ctx.capability_token)
        data = _require(res)
        drifted = ", ".join(data["drifted_features"]) or "-"
        return RoleOutput({"quality_findings": data},
                          f"göreli drift: {data['status']} [{drifted}]", (res.call_id,))


class VisionAnalysis:
    card = make_card("vision_analysis", ("vision.heatmap", "vision.score"), "none",
                     "experiment_args", "experiment_summary")

    def handle(self, ctx: RoleContext) -> RoleOutput:
        res = call_tool(ctx.tools, self.card, "experiment_summary", _experiment_args(ctx.spec),
                        ctx.trace_id,
                        ctx.capability_token)
        data = _require(res)
        conds = {n: data["conditions"][n] for n in target_conditions(ctx.spec.target)
                 if n in data["conditions"]}
        scores = ", ".join(f"{n}={c['image_auroc']:.3f}" if c["image_auroc"] is not None
                           else f"{n}=–" for n, c in conds.items())
        return RoleOutput({"vision_findings": {"target_conditions": conds,
                                               "threshold": data["threshold"]}},
                          f"hedef koşul AUROC: {scores}", (res.call_id,))


class Hypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    statement: str
    kind: Literal["data", "model", "both"]
    conditions: list[str]
    uncertainty: str


class HypothesisSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hypotheses: list[Hypothesis]


def rule_hypotheses(spec: CaseSpec, summary: Mapping[str, Any],
                    quality: Mapping[str, Any] | None) -> HypothesisSet:
    conds = [n for n in target_conditions(spec.target) if n in summary["conditions"]]
    out: list[Hypothesis] = []
    if quality and quality.get("status") == "drift":
        feats = ", ".join(quality.get("drifted_features", [])) or "kalite"
        out.append(Hypothesis(statement=f"Hedef koşulda {feats} kayması hataların veri kaynaklı "
                                        "olabileceğini düşündürüyor.", kind="data",
                              conditions=conds, uncertainty="Kural tabanlı tarama; nedensel "
                                                            "teşhis değildir."))
    errors = sum(summary["conditions"][n]["false_negatives"]
                 + summary["conditions"][n]["false_positives"] for n in conds)
    if errors:
        out.append(Hypothesis(statement=f"Hedef koşullarda {errors} hatalı sınıflama var; model "
                                        "yapılandırması duyarlılığı sınırlıyor olabilir.",
                              kind="model", conditions=conds,
                              uncertainty="Kural tabanlı; veri ve model etkileri ayrıştırılmadı."))
    if not out:
        out.append(Hypothesis(statement="Belirgin hata veya kalite kayması yok.", kind="both",
                              conditions=conds, uncertainty="Örnek sayısı küçük olabilir."))
    return HypothesisSet(hypotheses=out)


class FailureAnalysis:
    card = make_card("failure_analysis", ("failure.fp_fn", "failure.hypothesis"), "reasoning",
                     "experiment_summary", "hypothesis_set")
    prompt_id = "failure_analysis.hypotheses"

    def handle(self, ctx: RoleContext) -> RoleOutput:
        res = call_tool(ctx.tools, self.card, "experiment_summary", _experiment_args(ctx.spec),
                        ctx.trace_id,
                        ctx.capability_token)
        summary = _require(res)
        quality = ctx.state.get("quality_findings")

        def fallback() -> HypothesisSet:
            return rule_hypotheses(ctx.spec, summary, quality)

        found, record = _ask(ctx, self.card, self.prompt_id, {
            "category": ctx.spec.category, "target": ctx.spec.target,
            "summary": _dump(summary), "quality": _dump(quality)}, HypothesisSet, fallback)
        hyps = found if found.hypotheses else fallback()
        items = hyps.model_dump(mode="json")["hypotheses"][:4]
        return RoleOutput({"hypotheses": items},
                          f"{len(items)} hipotez ({_source(record)})", (res.call_id,), record,
                          tuple(h["statement"] for h in items))


def plan_schema(allowed: Sequence[str]) -> type[BaseModel]:
    action_id = Literal[tuple(allowed)]  # type: ignore[valid-type]
    item = create_model("PlannedAction", __config__=ConfigDict(extra="forbid"),
                        action_id=(action_id, ...), rationale=(str, ...))
    return create_model("CandidatePlan", __config__=ConfigDict(extra="forbid"),
                        candidates=(list[item], ...))  # type: ignore[valid-type]


class Planner:
    card = make_card("planner", ("plan.experiment",), "reasoning", "catalog_listing",
                     "candidate_plan")
    prompt_id = "planner.candidates"

    def handle(self, ctx: RoleContext) -> RoleOutput:
        res = call_tool(ctx.tools, self.card, "action_catalog", {"family": ctx.spec.family},
                        ctx.trace_id,
                        ctx.capability_token)
        listing = _require(res)
        allowed = [a["id"] for a in listing["actions"]]
        if not allowed:
            return RoleOutput({"experiment_candidates": []}, "uygulanabilir eylem yok",
                              (res.call_id,))
        schema = plan_schema(allowed)
        quality = ctx.state.get("quality_findings")
        signal = (QualitySignal.model_validate(quality) if quality else
                  QualitySignal(target=ctx.spec.target, status="not_applicable", n_images=0))

        def fallback() -> BaseModel:
            order = [a for a in rule_order(signal) if a in allowed]
            order += [a for a in allowed if a not in order]
            return schema(candidates=[{"action_id": a, "rationale": "kural (B6 sırası, DEC-004)"}
                                      for a in order[:MAX_CANDIDATES]])

        plan, record = _ask(ctx, self.card, self.prompt_id, {
            "target": ctx.spec.target, "quality": _dump(quality),
            "hypotheses": _dump(ctx.state.get("hypotheses")),
            "catalog": _dump(listing["actions"])}, schema, fallback)
        items: list[dict[str, str]] = []
        for c in plan.candidates:
            if c.action_id in allowed and all(i["action_id"] != c.action_id for i in items):
                items.append({"action_id": c.action_id, "rationale": c.rationale})
        if not items:
            items = [{"action_id": c.action_id, "rationale": c.rationale}
                     for c in fallback().candidates]
        items = items[:MAX_CANDIDATES]
        chosen = ", ".join(i["action_id"] for i in items)
        return RoleOutput({"experiment_candidates": items},
                          f"{len(items)} aday: {chosen} ({_source(record)})", (res.call_id,),
                          record)


class EvidenceResearch:
    card = make_card("evidence_research", ("evidence.retrieval",), "none", "hypothesis_set",
                     "evidence_links")

    def handle(self, ctx: RoleContext) -> RoleOutput:
        links: list[dict[str, Any]] = []
        calls: list[str] = []
        for index, hyp in enumerate(ctx.state.get("hypotheses") or [], start=1):
            res = call_tool(ctx.tools, self.card, "evidence_search",
                            {"query": hyp["statement"], "k": 2}, ctx.trace_id,
                            ctx.capability_token)
            calls.append(res.call_id)
            hits = (res.data or {}).get("hits", []) if res.ok else []
            links.append({"claim_id": f"h{index}", "claim": hyp["statement"],
                          "evidence_ids": [h["passage"]["passage_id"] for h in hits]})
        found = sum(len(link["evidence_ids"]) for link in links)
        return RoleOutput({"evidence": links}, f"{len(links)} iddia, {found} pasaj",
                          tuple(calls))


class SingleAgent:
    """B3: tek LLM ajanı (needs §12.1). Aynı araçlara ve kataloğa erişir; teşhis ve planı tek
    çağrıda üretir. Uzman ayrışması ve Judge yoktur; ayrışmanın etkisi B4 ile ölçülür."""

    card = make_card("single_agent", ("plan.experiment",), "reasoning", "case_spec",
                     "candidate_plan")
    prompt_id = "single_agent.plan"

    def handle(self, ctx: RoleContext) -> RoleOutput:
        token = ctx.capability_token
        q_res = call_tool(ctx.tools, self.card, "quality_signal",
                          {"category": ctx.spec.category, "target": ctx.spec.target},
                          ctx.trace_id, token)
        e_res = call_tool(ctx.tools, self.card, "experiment_summary", _experiment_args(ctx.spec),
                          ctx.trace_id, token)
        c_res = call_tool(ctx.tools, self.card, "action_catalog", {"family": ctx.spec.family},
                          ctx.trace_id, token)
        calls = (q_res.call_id, e_res.call_id, c_res.call_id)
        quality, summary, listing = _require(q_res), _require(e_res), _require(c_res)
        allowed = [a["id"] for a in listing["actions"]]
        if not allowed:
            return RoleOutput({"quality_findings": quality, "experiment_candidates": []},
                              "uygulanabilir eylem yok", calls)
        schema = plan_schema(allowed)
        signal = QualitySignal.model_validate(quality)

        def fallback() -> BaseModel:
            order = [a for a in rule_order(signal) if a in allowed]
            order += [a for a in allowed if a not in order]
            return schema(candidates=[{"action_id": a, "rationale": "kural (B6 sırası, DEC-004)"}
                                      for a in order[:MAX_CANDIDATES]])

        plan, record = _ask(ctx, self.card, self.prompt_id, {
            "category": ctx.spec.category, "target": ctx.spec.target,
            "quality": _dump(quality), "summary": _dump(summary),
            "catalog": _dump(listing["actions"])}, schema, fallback)
        items: list[dict[str, str]] = []
        for c in plan.candidates:
            if c.action_id in allowed and all(i["action_id"] != c.action_id for i in items):
                items.append({"action_id": c.action_id, "rationale": c.rationale})
        if not items:
            items = [{"action_id": c.action_id, "rationale": c.rationale}
                     for c in fallback().candidates]
        items = items[:MAX_CANDIDATES]
        chosen = ", ".join(i["action_id"] for i in items)
        return RoleOutput({"quality_findings": quality, "experiment_candidates": items},
                          f"{len(items)} aday: {chosen} ({_source(record)})", calls, record)


def default_roles() -> dict[RoleId, Role]:
    return {"data_reliability": DataReliability(), "vision_analysis": VisionAnalysis(),
            "failure_analysis": FailureAnalysis(), "evidence_research": EvidenceResearch(),
            "planner": Planner()}
