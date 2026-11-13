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
    "single_agent": frozenset({"quality_findings", "experiment_candidates"}),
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
