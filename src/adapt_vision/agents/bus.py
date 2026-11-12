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
