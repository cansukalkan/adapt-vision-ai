"""B5 ≡ E4: dinamik çok ajan + D-BADE skorlayıcı (needs §11.3; DEC-005).

Ajanlar aday üretir (plan ∩ uygulanabilir komşular). Seçimi deterministik skorlayıcı yapar; LLM'in
sözel değerlendirmesi sayısal fayda sayılmaz (needs §11.3):

    cost_fraction(a) = max_k upper_cost(a)[k] / max(B[k], ε)
    score(a)         = [mu(a|s) + β·sigma(a|s)] / [ε + cost_fraction(a)]

  Pay negatifse bölme yerine çarpım kullanılır: `pay × (ε + cost_fraction)`. Aksi hâlde pahalı ve
  kötü aday, ucuz ve kötü adaydan yüksek skor alırdı (DEC-005 §2; sonuç görülmeden kayıtlı).

- **mu, sigma:** eylem ailesi (D/M) başına ampirik tahmin. Ortak pilot öncülü (`n0` sahte gözlem)
  koşu içindeki gözlenen kazanımlarla güncellenir. Kazanım `q_target − incumbent_q` (adım öncesi)
  olarak ölçülür. Başarısız ya da geçersiz deney, ailenin pilot ortalamasından bir sigma kötü bir
  gözlem sayılır.
- **Keşif kotası:** başlangıçta her aileden en yüksek skorlu bir aday denenir (needs §11.3: bir
  veri ve bir model başlangıç deneyi; bütçeye dahildir).
- **Durma:** kota bittikten sonra en iyi iyimser kazanım `mu + β·sigma` en küçük kazanımın
  (`min_gain`) altındaysa politika durur (needs §11.1 "Stop").
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.policy import StepRecord
from adapt_vision.execution.evaluator import upper_cost
from adapt_vision.policies.agentic import Advice, AdvisedPolicy, Advisor
from adapt_vision.policies.base import PolicyState, Proposal
from adapt_vision.policies.candidates import Candidate

FAMILIES = (ActionFamily.DATA, ActionFamily.MODEL)


class FamilyPrior(DomainModel):
    mu: float
    sigma: float
    n: int


class DbadeParams(DomainModel):
    version: str
    beta: float
    epsilon: float
    n0: float
    explore: tuple[ActionFamily, ...]
    priors: dict[ActionFamily, FamilyPrior]
    prior_source: str


def cost_fraction(ids: tuple[str, ...], catalog: ActionCatalog,
                  budget: Mapping[str, float], epsilon: float) -> float:
    cost = upper_cost(ids, catalog)
    return max((cost.get(k, 0.0) / max(limit, epsilon) for k, limit in budget.items()),
               default=0.0)


def score(optimistic: float, cost_fraction: float, epsilon: float) -> float:
    denominator = epsilon + cost_fraction
    return optimistic / denominator if optimistic >= 0 else optimistic * denominator


@dataclass
class Estimator:
    params: DbadeParams
    gains: dict[ActionFamily, list[float]] = field(default_factory=dict)

    def add(self, family: ActionFamily, gain: float) -> None:
        self.gains.setdefault(family, []).append(gain)

    def estimate(self, family: ActionFamily) -> tuple[float, float]:
        prior, n0 = self.params.priors[family], self.params.n0
        seen = self.gains.get(family, [])
        n = len(seen)
        mu = (n0 * prior.mu + sum(seen)) / (n0 + n)
        spread = (n0 * prior.sigma ** 2 + sum((g - mu) ** 2 for g in seen)) / (n0 + n)
        return mu, math.sqrt(spread) / math.sqrt(1 + n)


@dataclass(frozen=True)
class Scored:
    candidate: Candidate
    family: ActionFamily
    mu: float
    bonus: float  # β·sigma
    cost_fraction: float
    score: float

    @property
    def optimistic(self) -> float:
        return self.mu + self.bonus


class Dbade(AdvisedPolicy):
    def __init__(self, advisor: Advisor, params: DbadeParams, policy_id: str = "b5") -> None:
        super().__init__(policy_id, advisor)
        self.params = params
        self.estimator = Estimator(params)
        self.quota = list(params.explore)
        self._pending: tuple[ActionFamily, float] | None = None
        self.scores: list[dict[str, float | str]] = []

    def score_all(self, state: PolicyState, pool: list[Candidate]) -> list[Scored]:
        p = self.params
        out: list[Scored] = []
        for c in pool:
            family = state.catalog.get(c.action).family
            mu, sigma = self.estimator.estimate(family)
            cf = cost_fraction(c.action_ids, state.catalog, state.spec.budget, p.epsilon)
            out.append(Scored(c, family, mu, p.beta * sigma, cf,
                              score(mu + p.beta * sigma, cf, p.epsilon)))
        return sorted(out, key=lambda s: -s.score)  # kararlı: eşitlikte plan sırası korunur

    def choose(self, state: PolicyState, advice: Advice,
               pool: list[Candidate]) -> tuple[Candidate, str]:
        ranked = self.score_all(state, pool)
        pick, why = ranked[0], "skor"
        for family in list(self.quota):
            match = next((s for s in ranked if s.family is family), None)
            self.quota.remove(family)
            if match is not None:
                pick, why = match, f"keşif kotası ({family.value})"
                break
        self.scores = [{"action": s.candidate.action, "mu": s.mu, "bonus": s.bonus,
                        "cost_fraction": s.cost_fraction, "score": s.score} for s in ranked]
        self._pending = (pick.family, state.incumbent_q)
        alts = "; ".join(f"{s.candidate.action}={s.score:.3f}" for s in ranked)
        return pick.candidate, (f"D-BADE {why}: {pick.candidate.action} mu={pick.mu:+.4f} "
                                f"βσ={pick.bonus:.4f} cf={pick.cost_fraction:.3f} | {alts} "
                                f"({advice.case_id})")

    def halt(self, state: PolicyState, pool: list[Candidate]) -> str | None:
        if self.quota or not pool:
            return None
        best = max(self.score_all(state, pool), key=lambda s: s.optimistic)
        if best.optimistic < state.spec.tolerances.min_gain:
            return (f"D-BADE: en iyi iyimser kazanım {best.optimistic:+.4f} < min_gain "
                    f"{state.spec.tolerances.min_gain}")
        return None

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        if record is None or record.kind != "fit" or self._pending is None:
            return
        family, before = self._pending
        self._pending = None
        if record.q_target is not None and record.status in ("accepted", "rejected"):
            self.estimator.add(family, record.q_target - before)
        else:
            prior = self.params.priors[family]
            self.estimator.add(family, prior.mu - prior.sigma)
