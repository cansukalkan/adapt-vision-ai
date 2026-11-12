"""Politika kimliği → uygulama (DEC-004 §4). E3 ≡ B0; E4 ≡ B5, B3 ve B4 S5'tedir."""

from __future__ import annotations

from collections.abc import Callable

from adapt_vision.domain.enums import ActionFamily
from adapt_vision.policies.base import SelectionPolicy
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
POLICY_IDS = tuple(_FACTORIES)


def build_policy(policy_id: str) -> SelectionPolicy:
    if policy_id not in _FACTORIES:
        raise ValueError(f"bilinmeyen politika: {policy_id} (geçerli: {', '.join(POLICY_IDS)})")
    return _FACTORIES[policy_id]()
