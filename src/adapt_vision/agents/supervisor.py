"""Supervisor: deterministik durum makinesi ve koşullu rol aktivasyonu.

needs §10, §10.1; ADR-002. Bir döngü dört adımdır:
1. Vaka gerçekleri araçlardan okunur: göreli kalite sinyali ve incumbent deney özeti.
2. Sinyaller türetilir. TAG grafı hangi rollerin aktive edileceğini ve çağrılmayan rollerin
   nedenini verir.
3. Aktif roller bağımlılık sırasıyla (`PIPELINE`) görev alır. Her rol öneri gönderir;
   Supervisor durumu sürüm denetimiyle uygular. Failure Analysis → Planner aktarımı bir alt
   görevdir (A2A).
4. Her rol için `AgentDecision` yazılır: aktif mi atlandı mı, gerekçe, çıktı, LLM ve araç
   çağrıları.

Supervisor LLM kullanmaz; LLM rol seçemez ve kapı geçemez (ADR-002). Çıktılar `case.json`,
`decisions.jsonl` ve `case_state.json`'dır. Olaylar (mesaj, araç, LLM) çağıranın verdiği
`log`'a yazılır.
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
from adapt_vision.agents.roles import CaseSpec, Role, RoleContext, call_tool, make_card
from adapt_vision.agents.routing import Activation, CaseFacts, TagGraph, derive_signals
from adapt_vision.agents.state import CaseState, TaskBoard
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.domain.agents import AgentCard, AgentDecision, AgentTask, RoleId
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.policies.objective import target_conditions
from adapt_vision.storage.atomic import json_bytes, replace_bytes_atomic
from adapt_vision.storage.events import EventLog

SUPERVISOR = make_card("supervisor", ("orchestrate.route",), "none", "case_spec", "case_result")
PIPELINE: tuple[RoleId, ...] = ("data_reliability", "vision_analysis", "failure_analysis",
                                "planner")


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    signals: tuple[str, ...]
    activation: Activation
    decisions: tuple[AgentDecision, ...]
    state: dict[str, Any]
    state_version: int


def case_facts(spec: CaseSpec, tools: ToolGateway,
               trace_id: str) -> tuple[CaseFacts, tuple[str, ...]]:
    quality = call_tool(tools, SUPERVISOR, "quality_signal",
                        {"category": spec.category, "target": spec.target}, trace_id)
    summary = call_tool(tools, SUPERVISOR, "experiment_summary",
                        {"category": spec.category, "seed": spec.seed,
                         "config_key": spec.config_key}, trace_id)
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
    clock: Callable[[], datetime] | None = None,
) -> CaseResult:
    now = clock or (lambda: datetime.now(UTC))
    case_id = trace_id = spec.case_id()
    registry = AgentRegistry()
    registry.register(SUPERVISOR)
    for role in roles.values():
        registry.register(role.card)
    bus = MessageBus(registry, graph, log=log)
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

    facts, fact_calls = case_facts(spec, tools, trace_id)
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
        bus.send(envelope(requester, role.card.id, kind="request", case_id=case_id,
                          trace_id=trace_id, clock=now, task_id=task.task_id))
        bus.receive(role.card.id)
        board.transition(task.task_id, "working")
        out = role.handle(RoleContext(spec=spec, tools=tools, gateway=gateway,
                                      trace_id=trace_id, state=state.snapshot(), ledger=ledger))
        proposal = envelope(role.card, SUPERVISOR.id, kind="proposal", case_id=case_id,
                            trace_id=trace_id, clock=now, task_id=task.task_id,
                            state_version=state.version, payload={"patch": out.patch},
                            tool_result_ids=out.tool_call_ids, hypotheses=out.hypotheses)
        bus.send(proposal)
        bus.receive(SUPERVISOR.id)
        state.apply(proposal)
        if role_id == "failure_analysis" and planner_active:
            failure_task = board.get(task.task_id)
        else:
            board.transition(task.task_id, "completed", result_ref=f"state@{state.version}")
        record = out.llm_record
        costs = ({"llm_input_tokens": float(record.usage.virtual_input_tokens),
                  "llm_output_tokens": float(record.usage.output_tokens)} if record else {})
        decide(role.card, True, f"{activation.reasons[role.card.id]} | {out.rationale}",
               output=out.patch, llm_call_id=record.call_id if record else None,
               tool_call_ids=out.tool_call_ids, costs=costs,
               input_refs=(f"state@{proposal.state_version}",))
    if failure_task is not None:
        board.transition(failure_task.task_id, "working")
        board.transition(failure_task.task_id, "completed", result_ref=f"state@{state.version}")

    plan = [c["action_id"] for c in state.get("experiment_candidates", []) or []]
    status = "planned" if plan else "no_action"
    own({"status": status, "plan": plan})
    decide(SUPERVISOR, True, activation.reasons[SUPERVISOR.id],
           output={"status": status, "plan": plan}, tool_call_ids=fact_calls,
           alternatives=tuple(sorted(activation.skipped)))

    out_dir.mkdir(parents=True, exist_ok=True)
    replace_bytes_atomic(out_dir / "case.json", json_bytes({
        "case_id": case_id, "spec": spec.model_dump(mode="json"),
        "facts": facts.model_dump(mode="json"), "signals": list(activation.signals),
        "active": list(activation.active), "reasons": activation.reasons,
        "skipped": activation.skipped, "static": static}))
    _write_jsonl(out_dir / "decisions.jsonl", [d.model_dump(mode="json") for d in decisions])
    replace_bytes_atomic(out_dir / "case_state.json",
                         json_bytes({"version": state.version, "state": state.snapshot()}))
    return CaseResult(case_id, activation.signals, activation, tuple(decisions),
                      state.snapshot(), state.version)
