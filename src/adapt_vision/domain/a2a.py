"""Ajanlar arası iletişim (A2A, DEC-011 §2).

- **Ajan kartı:** rolün kimliği, departmanı, yetenek etiketleri (TAG), izinli eylemleri ve
  imza anahtarının parmak izi. Bir ajan başka bir ajana iş devretmeden önce kartına bakılarak
  yetkinliği doğrulanabilir.
- **Görev yaşam döngüsü:** ``submitted → working → completed | failed``; kapı reddi
  ``submitted → rejected``. Geçişler durum makinesiyle denetlenir.
- Görevler gerçek olay akışından kurulur: ``handoff`` + ``task_assigned`` → submitted,
  ``tool_started`` → working, ``tool_completed`` → completed, ``tool_failed`` → failed.
  Kuraldışı bir sıra görülürse (ör. başlamadan bitmiş görev) ``violations`` listesine yazılır.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

A2A_VERSION = "a2a-lite-1.0"
TaskState = Literal["submitted", "working", "completed", "failed", "rejected"]
TRANSITIONS: dict[str | None, set[str]] = {
    None: {"submitted", "working"},          # ilk görev kuyruktan doğrudan başlayabilir
    "submitted": {"working", "rejected"},
    "working": {"working", "completed", "failed"},
    "completed": set(),
    "failed": {"submitted"},                 # yeniden deneme yeni bir gönderimle başlar
    "rejected": set(),
}


class AgentCard(BaseModel):
    protocol: str = A2A_VERSION
    role_id: str
    display_name: str
    department: str | None
    capabilities: list[str]
    allowed_actions: list[str]
    key_id: str | None = Field(description="Ed25519 açık anahtar parmak izi (DEC-011 §7)")
    transport: str = "PostgreSQL iş kuyruğu + olay akışı (SSE / WebSocket)"


class TaskTransition(BaseModel):
    state: TaskState
    at: str
    seq: int


class A2ATask(BaseModel):
    protocol: str = A2A_VERSION
    task_id: str
    trace_id: str
    step: str
    from_role: str | None
    to_role: str
    state: TaskState
    history: list[TaskTransition]


def cards(layout, capabilities: dict[str, Any], permissions: dict[str, tuple[str, ...]],
          public_keys: dict[str, dict[str, Any]]) -> list[AgentCard]:
    departments = {d.department_id: d.name for d in layout.departments}
    return [AgentCard(role_id=a.role_id, display_name=a.display_name,
                      department=departments.get(a.department_id),
                      capabilities=capabilities["roles"].get(a.role_id, []),
                      allowed_actions=list(permissions.get(a.role_id, ())),
                      key_id=(public_keys.get(a.role_id) or {}).get("key_id"))
            for a in layout.agents]


_EVENT_STATE = {"tool_started": "working", "tool_progress": "working",
                "tool_completed": "completed", "tool_failed": "failed"}


def tasks_from_events(events: list[Any]) -> tuple[list[A2ATask], list[str]]:
    """Olaylardan A2A görevleri ve kural ihlalleri (sıra numarasına göre sıralı olaylar)."""
    tasks: dict[str, dict[str, Any]] = {}
    pending: dict[str, tuple[str | None, int, str]] = {}  # alıcı rol → (gönderen, seq, zaman)
    violations: list[str] = []

    def move(task: dict[str, Any], state: str, seq: int, at: str) -> None:
        current = task["state"]
        if state not in TRANSITIONS[current]:
            violations.append(f"{task['task_id']}: {current or 'başlangıç'} → {state} "
                              f"geçişi kuraldışı (olay {seq})")
        task["state"] = state
        task["history"].append({"state": state, "at": at, "seq": seq})

    for event in events:
        at = event.occurred_at.isoformat() if hasattr(event.occurred_at, "isoformat") \
            else str(event.occurred_at)
        if event.event_type == "handoff" and event.target_role_id:
            pending[event.target_role_id] = (event.role_id, event.seq, at)
            continue
        state = _EVENT_STATE.get(event.event_type)
        if state is None or not event.task_id:
            continue
        task = tasks.get(event.task_id)
        if task is None:
            sender = pending.pop(event.role_id, None)
            task = {"task_id": event.task_id, "trace_id": event.trace_id,
                    "step": event.task_id.split(":")[-1], "from_role": sender[0] if sender
                    else None, "to_role": event.role_id, "state": None, "history": []}
            tasks[event.task_id] = task
            if sender:
                move(task, "submitted", sender[1], sender[2])
        if state == "working" and task["state"] == "working":
            continue  # ilerleme olayı: durum aynı kalır
        move(task, state, event.seq, at)
    return [A2ATask(**t) for t in tasks.values()], violations
