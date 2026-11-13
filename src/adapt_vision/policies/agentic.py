"""Ajan danışmanlı politikalar: B3 tek ajan, B4 statik çok ajan (needs §12.1; DEC-005).

Aday kaynağı ajan vakasının planıdır (`run_case`; S4 retro aksiyonu 3). Politika yalnız seçer:
- bütçe, kabul ve durma `runner`'dadır;
- LLM token maliyeti aynı bütçe defterinden düşülür (`state.ledger`).

Planlar katalog enum'uyla sınırlıdır. Plan dışı ya da o an uygulanamaz eylem yürütülmez (needs §10).
Danışman, incumbent değiştiğinde yeniden çağrılır; incumbent aynı kaldıkça aynı plan kullanılır.
Böylece token maliyeti adım sayısıyla değil, teşhis gereksinimiyle artar.

Ajanlar da kalite sinyalini kullandığı için ilk adım `a_quality_profile` analizidir; B6 ile aynı
biçimde bütçeye yazılır (adil karşılaştırma, DEC-004 §1).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from adapt_vision.domain.policy import StepRecord
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.policies.base import PolicyState, Proposal
from adapt_vision.policies.candidates import Candidate, compose

QUALITY_ACTION = "a_quality_profile"


@dataclass(frozen=True)
class AdviceRequest:
    config_key: str
    incumbent_ids: tuple[str, ...]
    ledger: BudgetLedger | None


@dataclass(frozen=True)
class Advice:
    plan: tuple[str, ...]
    status: str
    case_id: str


Advisor = Callable[[AdviceRequest], Advice]


class AdvisedPolicy:
    """Ortak iskelet: kalite analizi, incumbent başına bir danışma, plan ∩ aday kümesi."""

    neighbor_based = True

    def __init__(self, policy_id: str, advisor: Advisor) -> None:
        self.id = policy_id
        self.advisor = advisor
        self.advice: Advice | None = None
        self.advised_for: tuple[str, ...] | None = None
        self.consultations = 0
        self._tried: set[str] = set()

    def _consult(self, state: PolicyState) -> Advice:
        if self.advice is None or self.advised_for != state.incumbent_ids:
            key = compose(state.initial, state.incumbent_ids, state.catalog).key()
            self.advice = self.advisor(AdviceRequest(key, state.incumbent_ids, state.ledger))
            self.advised_for = state.incumbent_ids
            self.consultations += 1
            self._tried = set()  # yeni incumbent: aynı eylem farklı yapılandırmadır
        return self.advice

    def planned(self, state: PolicyState) -> tuple[Advice, list[Candidate]]:
        advice = self._consult(state)
        by_action = {c.action: c for c in state.candidates}
        pool = [by_action[a] for a in advice.plan if a in by_action and a not in self._tried]
        return advice, pool

    def propose(self, state: PolicyState) -> Proposal:
        if state.quality is None:
            return Proposal((QUALITY_ACTION,), "kalite sinyali alınıyor (DEC-004 §1)")
        advice, pool = self.planned(state)
        if not pool:
            return Proposal.stop(f"ajan planında uygulanabilir aday kalmadı "
                                 f"({advice.case_id}: {advice.status})")
        halt = self.halt(state, pool)
        if halt is not None:
            return Proposal.stop(halt)
        chosen, rationale = self.choose(state, advice, pool)
        self._tried.add(chosen.action)
        return Proposal(chosen.action_ids, rationale)

    def halt(self, state: PolicyState, pool: list[Candidate]) -> str | None:
        return None

    def choose(self, state: PolicyState, advice: Advice,
               pool: list[Candidate]) -> tuple[Candidate, str]:
        position = advice.plan.index(pool[0].action) + 1
        return pool[0], (f"ajan planı {position}/{len(advice.plan)}: {pool[0].action} "
                         f"({advice.case_id})")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None
