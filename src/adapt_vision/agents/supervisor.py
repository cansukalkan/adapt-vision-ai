"""Supervisor: deterministik durum makinesi, koşullu roller ve kapılar (ADR-002, ADR-011).

Bir döngü beş adımdır:
1. Vaka gerçekleri araçlardan okunur: göreli kalite sinyali ve incumbent deney özeti.
2. Sinyaller türetilir. TAG grafı hangi rollerin aktive edileceğini ve çağrılmayan rollerin
   nedenini verir. Supervisor ve Judge her döngüde aktiftir.
3. Aktif roller bağımlılık sırasıyla (`PIPELINE`) görev alır: veri, görsel, hata, kanıt, plan.
   Her rol öneri gönderir; Supervisor durumu sürüm denetimiyle uygular. Failure Analysis →
   Planner aktarımı bir alt görevdir (A2A).
4. Judge kapısı (verilmişse) çıktıları doğrular. `accept` dışındaki kararda plan düşer: durum
   `judge_revise` ya da `judge_abstain` olur. Judge verilmezse bu, "kanıt doğrulayıcı yok"
   ablation'ıdır.
5. Her rol için `AgentDecision` yazılır.

Güvenlik bağlamı verilirse:
- kartlar açık anahtar taşır;
- her mesaj imzalanır ve veri yolu imzayı doğrular;
- her role, izinli araçlarıyla sınırlı kısa ömürlü bir yetki tokenı verilir;
- araç geçidi tokenı her çağrıda doğrular (ADR-011 §7).

Supervisor LLM kullanmaz; LLM rol seçemez ve kapı geçemez (ADR-002).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from adapt_vision.agents.bus import AgentRegistry, MessageBus, envelope
from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.judge import verdict_of
from adapt_vision.agents.research_tools import PERMISSIONS
from adapt_vision.agents.roles import CaseSpec, Role, RoleContext, call_tool, make_card
from adapt_vision.agents.routing import Activation, CaseFacts, TagGraph, derive_signals
from adapt_vision.agents.security import (
    KeyStore,
    TokenVerifier,
    envelope_verifier,
    issue_token,
    public_key_text,
    sign_envelope,
)
from adapt_vision.agents.state import CaseState, TaskBoard
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.domain.agents import A2AEnvelope, AgentCard, AgentDecision, AgentTask, RoleId
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.policies.objective import target_conditions
from adapt_vision.storage.atomic import json_bytes, replace_bytes_atomic
from adapt_vision.storage.events import EventLog

SUPERVISOR = make_card("supervisor", ("orchestrate.route",), "none", "case_spec", "case_result")
PIPELINE: tuple[RoleId, ...] = ("data_reliability", "vision_analysis", "failure_analysis",
                                "evidence_research", "planner", "single_agent")
VERDICT_STATUS = {"revise": "judge_revise", "abstain": "judge_abstain"}


@dataclass(frozen=True)
class SecurityContext:
    keystore: KeyStore


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    signals: tuple[str, ...]
    activation: Activation
    decisions: tuple[AgentDecision, ...]
    state: dict[str, Any]
    state_version: int


def case_facts(spec: CaseSpec, tools: ToolGateway, trace_id: str,
               token: str | None = None) -> tuple[CaseFacts, tuple[str, ...]]:
    quality = call_tool(tools, SUPERVISOR, "quality_signal",
                        {"category": spec.category, "target": spec.target}, trace_id, token)
    summary = call_tool(tools, SUPERVISOR, "experiment_summary",
                        {"category": spec.category, "seed": spec.seed,
                         "config_key": spec.config_key}, trace_id, token)
    if not summary.ok:
        error = summary.error or {}
        raise AdaptError(ErrorCode(error.get("code", ErrorCode.INSUFFICIENT_EVIDENCE)),
                         "incumbent deney özeti alınamadı", {"error": error})
    conditions = (summary.data or {})["conditions"]
    names = [n for n in target_conditions(spec.target) if n in conditions]
    facts = CaseFacts(
        quality_status=(quality.data or {}).get("status") if quality.ok else None,
        false_negatives=sum(conditions[n]["false_negatives"] for n in names),
        false_positives=sum(conditions[n]["false_positives"] for n in names),
        report_requested=spec.report_requested)
    return facts, (quality.call_id, summary.call_id)


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows)
    replace_bytes_atomic(path, text.encode("utf-8"))


def run_case(
    spec: CaseSpec,
    *,
    roles: Mapping[str, Role],
    tools: ToolGateway,
    graph: TagGraph,
    out_dir: Path,
    log: EventLog,
    gateway: LLMGateway | None = None,
    ledger: BudgetLedger | None = None,
    static: bool = False,
    judge: Role | None = None,
    security: SecurityContext | None = None,
    clock: Callable[[], datetime] | None = None,
) -> CaseResult:
    now = clock or (lambda: datetime.now(UTC))
    case_id = trace_id = spec.case_id()
    members = [*roles.values(), *([judge] if judge is not None else [])]
    keys = security.keystore if security is not None else None
    registry = AgentRegistry()
    for card in (SUPERVISOR, *(m.card for m in members)):
        registry.register(keys.card(card) if keys is not None else card)
    bus = MessageBus(registry, graph, log=log,
                     verifier=envelope_verifier(registry) if keys is not None else None)
    tokens: dict[str, str | None] = {}
    if keys is not None:
        sup_key = keys.private_key(SUPERVISOR.id)
        tools.token_verifier = TokenVerifier(public_key_text(sup_key), issuer=SUPERVISOR.id)
        for card in registry.cards():
            tokens[card.id], _ = issue_token(sup_key, issuer=SUPERVISOR.id, subject=card.id,
                                             tools=sorted(PERMISSIONS.get(card.role, ())),
                                             case_id=case_id, now=now())

    def send(env: A2AEnvelope) -> None:
        if keys is not None:
            env = sign_envelope(env, keys.private_key(env.sender))
        bus.send(env)
        bus.receive(env.recipient)

    state, board = CaseState(case_id), TaskBoard(clock=now)
    decisions: list[AgentDecision] = []

    def decide(agent: AgentCard, activated: bool, reason: str, **fields: Any) -> None:
        decisions.append(AgentDecision(id=f"dec_{case_id}_{len(decisions) + 1}",
                                       trace_id=trace_id, case_id=case_id, role=agent.role,
                                       agent_id=agent.id, activated=activated, reason=reason,
                                       decided_at=now(), **fields))

    def own(patch: dict[str, Any]) -> None:
        state.apply(envelope(SUPERVISOR, SUPERVISOR.id, kind="proposal", case_id=case_id,
                             trace_id=trace_id, clock=now, state_version=state.version,
                             payload={"patch": patch}))

    def execute(role: Role, task: AgentTask, requester: AgentCard, reason: str) -> None:
        send(envelope(requester, role.card.id, kind="request", case_id=case_id,
                      trace_id=trace_id, clock=now, task_id=task.task_id))
        board.transition(task.task_id, "working")
        out = role.handle(RoleContext(spec=spec, tools=tools, gateway=gateway,
                                      trace_id=trace_id, state=state.snapshot(), ledger=ledger,
                                      capability_token=tokens.get(role.card.id)))
        proposal = envelope(role.card, SUPERVISOR.id, kind="proposal", case_id=case_id,
                            trace_id=trace_id, clock=now, task_id=task.task_id,
                            state_version=state.version, payload={"patch": out.patch},
                            tool_result_ids=out.tool_call_ids, hypotheses=out.hypotheses)
        send(proposal)
        state.apply(proposal)
        record = out.llm_record
        costs = ({"llm_input_tokens": float(record.usage.virtual_input_tokens),
                  "llm_output_tokens": float(record.usage.output_tokens)} if record else {})
        decide(role.card, True, f"{reason} | {out.rationale}", output=out.patch,
               llm_call_id=record.call_id if record else None, tool_call_ids=out.tool_call_ids,
               costs=costs, input_refs=(f"state@{proposal.state_version}",))

    facts, fact_calls = case_facts(spec, tools, trace_id, tokens.get(SUPERVISOR.id))
    signals = derive_signals(facts)
    activation = graph.activate(signals, registry.cards(), static=static)
    own({"activation": {"signals": list(activation.signals), "facts": facts.model_dump(
        mode="json"), "active": list(activation.active), "reasons": activation.reasons,
        "skipped": activation.skipped}})
    for agent_id, reason in activation.skipped.items():
        decide(registry.get(agent_id), False, reason)

    planner = roles.get("planner")
    planner_active = planner is not None and planner.card.id in activation.active
    failure_task: AgentTask | None = None
    for role_id in PIPELINE:
        role = roles.get(role_id)
        if role is None or role.card.id not in activation.active:
            continue
        if role_id == "planner" and failure_task is not None:
            task = board.handoff(failure_task.task_id, to=role.card.id,
                                 capability="plan.experiment")
            requester = registry.get(failure_task.recipient)
        else:
            task = board.create(case_id=case_id, sender=SUPERVISOR.id, recipient=role.card.id,
                                capability=role.card.capabilities[0])
            requester = SUPERVISOR
        execute(role, task, requester, activation.reasons[role.card.id])
        if role_id == "failure_analysis" and planner_active:
            failure_task = board.get(task.task_id)
        else:
            board.transition(task.task_id, "completed", result_ref=f"state@{state.version}")
    if failure_task is not None:
        board.transition(failure_task.task_id, "working")
        board.transition(failure_task.task_id, "completed", result_ref=f"state@{state.version}")

    if judge is not None and judge.card.id in activation.active:
        task = board.create(case_id=case_id, sender=SUPERVISOR.id, recipient=judge.card.id,
                            capability="validate.claim")
        execute(judge, task, SUPERVISOR, activation.reasons[judge.card.id])
        board.transition(task.task_id, "completed", result_ref=f"state@{state.version}")

    verdict = verdict_of(state.snapshot())
    plan = [c["action_id"] for c in state.get("experiment_candidates", []) or []]
    if verdict in VERDICT_STATUS:
        status, plan = VERDICT_STATUS[verdict], []
    else:
        status = "planned" if plan else "no_action"
    own({"status": status, "plan": plan})
    decide(SUPERVISOR, True, activation.reasons[SUPERVISOR.id],
           output={"status": status, "plan": plan, "verdict": verdict},
           tool_call_ids=fact_calls, alternatives=tuple(sorted(activation.skipped)))

    out_dir.mkdir(parents=True, exist_ok=True)
    replace_bytes_atomic(out_dir / "case.json", json_bytes({
        "case_id": case_id, "spec": spec.model_dump(mode="json"),
        "facts": facts.model_dump(mode="json"), "signals": list(activation.signals),
        "active": list(activation.active), "reasons": activation.reasons,
        "skipped": activation.skipped, "static": static, "judge": judge is not None,
        "secure": keys is not None}))
    _write_jsonl(out_dir / "decisions.jsonl", [d.model_dump(mode="json") for d in decisions])
    replace_bytes_atomic(out_dir / "case_state.json",
                         json_bytes({"version": state.version, "state": state.snapshot()}))
    return CaseResult(case_id, activation.signals, activation, tuple(decisions),
                      state.snapshot(), state.version)
