"""Adım adım seçim: bütün seçiciler aynı arayüzden geçer (DEC-007).

``select_next`` her adımda bir ``Decision`` döndürür: seçilen eylem (veya dur), gerekçe ve
bütün adayların satırları. Ortak kural: kalan nominal bütçeye sığmayan aday atlanır ve aday
hakkı harcamaz; sığan aday kalmazsa kampanya durur.

- Sabit sıralı seçiciler (``fixed``, ``fixed_data``, ``fixed_model``, ``random``, ``rule``)
  önceden belirlenmiş sıradaki ilk uygun adayı alır.
- ``dbade`` ailesi skorla seçer (``dbade.choose``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from adapt_vision.experiments.campaign import CampaignState, nominal_of
from adapt_vision.experiments.dbade import DbadeParams, Decision, Priors, bucket_of, choose
from adapt_vision.experiments.policies import POLICIES, Catalog

DBADE_POLICIES = ("dbade", "dbade_noq", "dbade_nocost")


@dataclass
class SelectionContext:
    """D-BADE'nin ihtiyaç duyduğu ek bilgi; sabit seçiciler kullanmaz."""

    signal: dict[str, Any] | None = None
    priors: Priors | None = None
    params: DbadeParams | None = None


def candidate_rows(order: list[str], state: CampaignState, catalog: Catalog,
                   evaluator: Any) -> list[dict[str, Any]]:
    """Denenmemiş adaylar, şu anki incumbent'a göre nominal maliyetleriyle (sıra korunur)."""
    done = {o.action_id for o in state.history}
    rows = []
    for action_id in order:
        if action_id in done:
            continue
        action = catalog.action(action_id)
        nominal = nominal_of(evaluator, state.incumbent.with_changes(action.changes),
                             state.condition)
        rows.append({"action_id": action_id, "family": action.family, "label": action.label_tr,
                     "nominal_seconds": nominal if nominal is not None else 0.0})
    return rows


def select_next(policy: str, order: list[str], state: CampaignState, catalog: Catalog,
                evaluator: Any, context: SelectionContext | None = None) -> Decision:
    rows = candidate_rows(order, state, catalog, evaluator)
    budget = catalog.budget.get("nominal_seconds")
    if not rows:
        return Decision(None, "Denenecek aday kalmadı.", [], selector=policy)
    if policy in DBADE_POLICIES:
        if context is None or context.priors is None or context.params is None:
            raise ValueError("D-BADE prior tablosu ve parametreleri ister.")
        if not budget:
            raise ValueError("D-BADE nominal bütçe ister (protokol kalibre edilmemiş).")
        bucket = (bucket_of(None, context.params) if policy == "dbade_noq"
                  else bucket_of(context.signal, context.params))
        history = [{"action_id": o.action_id, "family": o.family, "delta": o.delta}
                   for o in state.history if o.decision in ("accepted", "rejected")]
        decision = choose(rows, history, context.priors, context.params, bucket, budget,
                          state.spent_nominal, use_cost=policy != "dbade_nocost")
        decision.selector = policy
        return decision
    remaining = (budget - state.spent_nominal) if budget else None
    chosen = None
    for row in rows:
        row["affordable"] = remaining is None or row["nominal_seconds"] <= remaining + 1e-9
        if not row["affordable"]:
            row["verdict"] = "bütçeye sığmıyor"
        elif chosen is None:
            chosen = row
            row["verdict"] = "seçildi (sıradaki uygun aday)"
        else:
            row["verdict"] = "sırada daha geride"
    if chosen is None:
        return Decision(None, f"Bütçeye sığan aday kalmadı (kalan {remaining:.1f} sn).", rows,
                        selector=policy)
    return Decision(chosen["action_id"], f"{POLICIES[policy]}: sıradaki uygun aday "
                    f"{chosen['label']}.", rows, selector=policy)
