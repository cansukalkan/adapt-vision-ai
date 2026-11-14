"""Politika kimliği → uygulama (DEC-004 §4; DEC-005). E3 ≡ B0; E4 ≡ B5.

B3–B5 ajan danışmanı ister (`advisor`); B5 ayrıca dondurulmuş D-BADE parametrelerini kullanır.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from adapt_vision.domain.enums import ActionFamily
from adapt_vision.policies.agentic import AdvisedPolicy, Advisor
from adapt_vision.policies.base import SelectionPolicy
from adapt_vision.policies.dbade import Dbade, DbadeParams
from adapt_vision.policies.fixed import B0_ORDER, E1_ORDER, FixedOrder, NoAdaptation
from adapt_vision.policies.random_search import RandomSearch
from adapt_vision.policies.rule import RuleBased
from adapt_vision.policies.tpe import TpeSearch

_D, _M = ActionFamily.DATA, ActionFamily.MODEL
_FACTORIES: dict[str, Callable[[], SelectionPolicy]] = {
    "e0": NoAdaptation,
    "e1": lambda: FixedOrder("e1", E1_ORDER),
    "e2": lambda: TpeSearch("e2", (_M,)),
    "b0": lambda: FixedOrder("b0", B0_ORDER),
    "b1": RandomSearch,
    "b2": lambda: TpeSearch("b2", (_D, _M)),
    "b6": RuleBased,
}
AGENT_POLICIES = ("b3", "b4", "b5")
POLICY_IDS = (*_FACTORIES, *AGENT_POLICIES)
DBADE_PARAMS = Path("configs/policies/dbade_v2.json")
ADVISOR_MODE = {"b3": "single", "b4": "static", "b5": "dynamic"}


def load_dbade_params(path: Path = DBADE_PARAMS) -> DbadeParams:
    return DbadeParams.model_validate_json(path.read_text(encoding="utf-8"))


def build_policy(policy_id: str, *, advisor: Advisor | None = None,
                 params: DbadeParams | None = None) -> SelectionPolicy:
    if policy_id in AGENT_POLICIES:
        if advisor is None:
            raise ValueError(f"{policy_id} ajan danışmanı gerektirir (advisor)")
        if policy_id == "b5":
            return Dbade(advisor, params or load_dbade_params())
        return AdvisedPolicy(policy_id, advisor)
    if policy_id not in _FACTORIES:
        raise ValueError(f"bilinmeyen politika: {policy_id} (geçerli: {', '.join(POLICY_IDS)})")
    return _FACTORIES[policy_id]()
