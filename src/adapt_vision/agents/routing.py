"""TAG: yetenek etiketleme ve görev dağıtım grafı (ADR-011 §8; needs §10.1, §12.3).

Etiketler kontrollü sözlükten gelir (deterministik ve denetlenebilir). Sinyaller vaka
gerçeklerinden kodla çıkarılır. Graf, her sinyalin gerektirdiği yetenekleri ve rol çiftleri
arasındaki izinli aktarımları tanımlar. Aktivasyon sırasında her rol için gerekçe, çağrılmayan
roller için de neden kaydedilir. "Dinamik routing yok" ablation'ı `static=True` ile aynı grafı
kullanır. Rol sınırı her durumda uygulanır.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import Field, NonNegativeInt, PositiveInt, model_validator

from adapt_vision.domain.agents import AgentCard, Capability, RoleId
from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.policy import SignalStatus

CAPABILITIES = (
    "orchestrate.route", "quality.drift", "quality.profile", "vision.heatmap", "vision.score",
    "failure.fp_fn", "failure.hypothesis", "plan.experiment", "evidence.retrieval",
    "validate.claim", "validate.schema", "maintenance.priority", "decide.action",
    "run.experiment",
)
SIGNALS = ("quality_flag", "dev_failure", "evidence_gap", "tool_conflict", "clean_case")


class CaseFacts(DomainModel):
    quality_status: SignalStatus | None = None
    false_negatives: NonNegativeInt = 0
    false_positives: NonNegativeInt = 0
    claims_without_evidence: NonNegativeInt = 0
    tool_conflict: bool = False
    report_requested: bool = False


def derive_signals(facts: CaseFacts) -> frozenset[str]:
    signals: set[str] = set()
    if facts.quality_status == "drift":
        signals.add("quality_flag")
    if facts.false_negatives + facts.false_positives > 0:
        signals.add("dev_failure")
    if facts.claims_without_evidence > 0 or facts.report_requested:
        signals.add("evidence_gap")
    if facts.tool_conflict:
        signals.add("tool_conflict")
    return frozenset(signals or {"clean_case"})


class TagGraphSpec(DomainModel):
    version: str = Field(min_length=1)
    max_roles: PositiveInt = 6
    always: tuple[RoleId, ...] = ()
    signals: dict[str, tuple[Capability, ...]]
    edges: tuple[tuple[RoleId, RoleId], ...] = ()

    @model_validator(mode="after")
    def _vocabulary(self) -> TagGraphSpec:
        unknown = sorted(set(self.signals) - set(SIGNALS))
        if unknown:
            raise ValueError(f"bilinmeyen sinyal: {unknown}")
        caps = {c for tags in self.signals.values() for c in tags}
        unknown = sorted(caps - set(CAPABILITIES))
        if unknown:
            raise ValueError(f"sözlük dışı yetenek: {unknown}")
        return self


@dataclass(frozen=True)
class Activation:
    signals: tuple[str, ...]
    active: tuple[str, ...]
    reasons: dict[str, str]
    skipped: dict[str, str]


class TagGraph:
    def __init__(self, spec: TagGraphSpec) -> None:
        self.spec = spec
        self._edges = frozenset(spec.edges)

    @classmethod
    def load(cls, path: Path) -> TagGraph:
        return cls(TagGraphSpec.model_validate_json(path.read_text(encoding="utf-8")))

    def allows(self, sender: RoleId, recipient: RoleId) -> bool:
        return (sender, recipient) in self._edges

    def activate(self, signals: Collection[str], cards: Sequence[AgentCard], *,
                 static: bool = False) -> Activation:
        unknown = sorted(set(signals) - set(SIGNALS))
        if unknown:
            raise ValueError(f"bilinmeyen sinyal: {unknown}")
        needed = {cap: s for s in sorted(signals) for cap in self.spec.signals.get(s, ())}
        ordered = sorted(cards, key=lambda c: c.role not in self.spec.always)
        active: list[str] = []
        reasons: dict[str, str] = {}
        skipped: dict[str, str] = {}
        for card in ordered:
            matched = [cap for cap in card.capabilities if cap in needed]
            if card.role in self.spec.always:
                reason = "her döngüde aktif"
            elif static:
                reason = "statik aktivasyon (ablation: dinamik routing yok)"
            elif matched:
                reason = "; ".join(f"sinyal {needed[c]} → yetenek {c}" for c in matched)
            else:
                skipped[card.id] = "gerekli yetenek yok"
                continue
            if len(active) >= self.spec.max_roles:
                skipped[card.id] = f"rol sınırı ({self.spec.max_roles})"
                continue
            active.append(card.id)
            reasons[card.id] = reason
        return Activation(tuple(sorted(signals)), tuple(active), reasons, skipped)
