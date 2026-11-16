"""Kampanya yürütücüsü: seçicinin sırasıyla adayları dener ve kabul kapısını uygular (DEC-004).

Adım adım çalışır. Her adımın sonucu (``CandidateOutcome``) dışarıda kalıcı olarak saklanır;
yarıda kalan kampanya, saklanan adımlardan durumunu yeniden kurar ve kaldığı yerden sürer.

Durma nedenleri: aday sayısı sınırı, bütçe, art arda ``patience`` ret, aday kalmaması ya da
oturum kapısı (55. dakika kuralı; bu durumda kampanya **duraklar**, bitmez).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from adapt_vision.experiments.evaluate import ModelConfig
from adapt_vision.experiments.policies import Action, Catalog


class Evaluator(Protocol):
    def evaluate(self, config: ModelConfig, condition: str) -> dict[str, Any]: ...


def nominal_of(evaluator: Any, config: ModelConfig, condition: str) -> float | None:
    """Adayın nominal maliyeti (sn); değerlendirici desteklemiyorsa ``None``."""
    fn = getattr(evaluator, "nominal_cost", None)
    cost = fn(config, condition) if fn else None
    return None if cost is None else float(cost["nominal_seconds"])


# Oturum kapısı: tahmini süre (sn) → (izin var mı, gerekçe)
Gate = Callable[[float], tuple[bool, str]]


@dataclass
class CandidateOutcome:
    step_index: int
    action_id: str
    family: str
    decision: str  # accepted | rejected | failed | skipped
    auroc: float | None
    clean_auroc: float | None
    delta: float | None
    cost: dict[str, float]
    reason: str
    config: dict[str, Any] = field(default_factory=dict)


@dataclass
class CampaignState:
    condition: str
    incumbent: ModelConfig
    incumbent_auroc: float
    incumbent_clean: float
    spent_wall: float = 0.0
    spent_nominal: float = 0.0
    history: list[CandidateOutcome] = field(default_factory=list)
    family_cost: dict[str, float] = field(default_factory=dict)

    @property
    def consecutive_rejections(self) -> int:
        count = 0
        for outcome in reversed(self.history):
            if outcome.decision == "accepted":
                break
            if outcome.decision in ("rejected", "failed"):
                count += 1
        return count


def baseline_state(catalog: Catalog, condition: str, evaluator: Evaluator) -> tuple[
        CampaignState, dict[str, Any]]:
    """Başlangıç (E0) ölçümü. Ortak başlangıç maliyeti bütün seçicilerde aynıdır ve
    kampanya bütçesine yazılmaz (needs §12.2)."""
    base = ModelConfig.from_dict(catalog.baseline)
    target = evaluator.evaluate(base, condition)
    clean = target if condition == "clean" else evaluator.evaluate(base, "clean")
    state = CampaignState(condition, base, target["auroc"], clean["auroc"])
    return state, {"target": target, "clean": clean}


def estimate_cost(action: Action, state: CampaignState, catalog: Catalog) -> float:
    measured = state.family_cost.get(_cost_family(action))
    base = measured if measured is not None else action.prior_cost_seconds
    return base * catalog.budget["cost_safety_factor"]


def _cost_family(action: Action) -> str:
    """Maliyet ailesi: özellikleri yeniden çıkaran eylemler ile aynı özellikleri kullananlar."""
    heavy = {"input_size", "feature_layer", "data_transform", "bank_augment"}
    return "heavy" if heavy & set(action.changes) else "light"


def stop_reason(state: CampaignState, remaining: list[str], catalog: Catalog) -> str | None:
    tried = len(state.history)
    if tried >= catalog.budget["max_candidates"]:
        return f"Aday sınırına ulaşıldı ({int(catalog.budget['max_candidates'])})."
    if state.consecutive_rejections >= catalog.budget["patience"]:
        return f"Art arda {int(catalog.budget['patience'])} aday kabul edilmedi."
    if not remaining:
        return "Denenecek aday kalmadı."
    return None


def run_step(state: CampaignState, action: Action, evaluator: Evaluator, catalog: Catalog,
             gate: Gate | None = None) -> CandidateOutcome | None:
    """Bir adayı dener. Oturum kapısı izin vermezse ``None`` döner (kampanya duraklar)."""
    step = len(state.history)
    estimate = estimate_cost(action, state, catalog)
    if gate is not None:
        allowed, why = gate(estimate)
        if not allowed:
            return None
    candidate = state.incumbent.with_changes(action.changes)
    nominal = nominal_of(evaluator, candidate, state.condition)
    nominal_budget = catalog.budget.get("nominal_seconds")
    if nominal is not None and nominal_budget:
        over = state.spent_nominal + nominal > nominal_budget
        why = (f"Nominal bütçe yetmez: harcanan {state.spent_nominal:.1f} sn + aday "
               f"{nominal:.1f} sn > {nominal_budget:.1f} sn.")
    else:
        over = state.spent_wall + estimate > catalog.budget["wall_seconds"]
        why = (f"Bütçe yetmez: harcanan {state.spent_wall:.0f} sn + tahmin {estimate:.0f} sn > "
               f"{catalog.budget['wall_seconds']:.0f} sn.")
    if over:
        outcome = CandidateOutcome(step, action.action_id, action.family, "skipped", None, None,
                                   None, {"estimate_seconds": round(estimate, 1)}, why)
        state.history.append(outcome)
        return outcome
    extra = {} if nominal is None else {"nominal_seconds": round(nominal, 3)}
    try:
        target = evaluator.evaluate(candidate, state.condition)
        clean = target if state.condition == "clean" else evaluator.evaluate(candidate, "clean")
    except Exception as exc:  # başarısız deneme de maliyete ve geçmişe girer
        state.spent_nominal += nominal or 0.0  # başarısız deney de nominal maliyetini öder
        outcome = CandidateOutcome(step, action.action_id, action.family, "failed", None, None,
                                   None, {"estimate_seconds": round(estimate, 1), **extra},
                                   f"Deney başarısız: {exc}", candidate.to_dict())
        state.history.append(outcome)
        return outcome
    measured = [target] if clean is target else [target, clean]
    wall = sum(r["cost"]["wall_seconds"] for r in measured)
    cpu = sum(r["cost"]["cpu_seconds"] for r in measured)
    state.spent_wall += wall
    state.spent_nominal += nominal or 0.0
    state.family_cost[_cost_family(action)] = max(wall, state.family_cost.get(
        _cost_family(action), 0.0))
    delta = target["auroc"] - state.incumbent_auroc
    clean_drop = state.incumbent_clean - clean["auroc"]
    rules = catalog.guardrails
    if delta < rules["min_gain"]:
        decision, reason = "rejected", (f"Kazanım {delta:+.4f} < en az {rules['min_gain']}.")
    elif clean_drop > rules["max_clean_drop"]:
        decision, reason = "rejected", (f"Temiz koşulda düşüş {clean_drop:.4f} > "
                                        f"{rules['max_clean_drop']}.")
    else:
        decision, reason = "accepted", (f"Kazanım {delta:+.4f}; temiz koşulda değişim "
                                        f"{-clean_drop:+.4f}. Yeni incumbent.")
    outcome = CandidateOutcome(step, action.action_id, action.family, decision, target["auroc"],
                               clean["auroc"], round(delta, 5),
                               {"wall_seconds": round(wall, 3), "cpu_seconds": round(cpu, 3),
                                "estimate_seconds": round(estimate, 1), **extra},
                               reason, candidate.to_dict())
    if decision == "accepted":
        state.incumbent = candidate
        state.incumbent_auroc = target["auroc"]
        state.incumbent_clean = clean["auroc"]
    state.history.append(outcome)
    return outcome


def remaining_actions(order: list[str], state: CampaignState) -> list[str]:
    done = {o.action_id for o in state.history}
    return [a for a in order if a not in done]


def run_campaign(order: list[str], state: CampaignState, evaluator: Evaluator,
                 catalog: Catalog, gate: Gate | None = None) -> tuple[str, str]:
    """Kampanyayı bitene veya oturum kapısı durdurana kadar yürütür.

    Dönüş: (durum, gerekçe) — durum ``completed`` ya da ``paused``.
    """
    while True:
        remaining = remaining_actions(order, state)
        reason = stop_reason(state, remaining, catalog)
        if reason:
            return "completed", reason
        outcome = run_step(state, catalog.action(remaining[0]), evaluator, catalog, gate)
        if outcome is None:
            return "paused", "Oturum kapısı yeni adayı başlatmaya izin vermedi (55. dakika kuralı)."
        if outcome.decision == "skipped":
            return "completed", outcome.reason
