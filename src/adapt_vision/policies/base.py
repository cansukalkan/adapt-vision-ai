"""Seçim politikası arayüzü (needs §11.4 `select_with_frozen_policy`, §12.1; DEC-004).

Politika yalnız seçer. Bütçe, aday kuralı, kabul kapısı ve durma koşulları `runner` tarafından
bütün politikalara aynı biçimde uygulanır. Komşuluk tabanlı politikalar `state.candidates`
içinden seçer; bu liste değerlendirilmemiş ve bütçeye sığan adaylardır.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.policy import PolicyRunSpec, QualitySignal, StepRecord
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.execution.catalog import ExperimentConfig
from adapt_vision.policies.candidates import Candidate


@dataclass(frozen=True)
class Proposal:
    action_ids: tuple[str, ...] | None
    rationale: str

    @classmethod
    def stop(cls, rationale: str) -> Proposal:
        return cls(None, rationale)

    @property
    def is_stop(self) -> bool:
        return self.action_ids is None


@dataclass
class PolicyState:
    spec: PolicyRunSpec
    catalog: ActionCatalog
    initial: ExperimentConfig
    incumbent_ids: tuple[str, ...] = ()
    incumbent_q: float = 0.0
    evaluated: dict[str, float | None] = field(default_factory=dict)
    history: list[StepRecord] = field(default_factory=list)
    quality: QualitySignal | None = None
    candidates: list[Candidate] = field(default_factory=list)
    ledger: BudgetLedger | None = None  # ajan danışmanları LLM tokenını buradan düşer

    @property
    def step(self) -> int:
        return len(self.history) + 1


class SelectionPolicy(Protocol):
    id: str
    neighbor_based: bool

    def propose(self, state: PolicyState) -> Proposal: ...

    def observe(self, state: PolicyState, proposal: Proposal,
                record: StepRecord | None) -> None: ...
