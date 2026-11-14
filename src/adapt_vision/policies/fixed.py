"""Sabit sıra politikaları: E0, E1 ve B0 ≡ E3 (DEC-004 §4; needs §12.1).

Sıralar sonuç görülmeden, veri ve model eylemleri dönüşümlü olacak biçimde yazıldı. Her eylem bir
kez denenir; o an aday listesinde olmayan (değerlendirilmiş, uygulanamaz veya bütçeye sığmayan)
eylem atlanır ve yeniden denenmez (bütçe yalnız azalır).
"""

from __future__ import annotations

from collections.abc import Sequence

from adapt_vision.domain.policy import StepRecord
from adapt_vision.policies.base import PolicyState, Proposal

E1_ORDER = ("d_illum_gain", "d_illum_flatfield", "d_aug_photometric", "d_resize_320")
B0_ORDER = ("d_illum_gain", "m_pc_coreset_010", "d_illum_flatfield", "m_pc_neighbors_3",
            "d_aug_photometric", "m_pc_coreset_005", "d_resize_320")


def next_in_order(order: Sequence[str], state: PolicyState, tried: set[str]) -> Proposal | None:
    by_action = {c.action: c for c in state.candidates}
    for position, action in enumerate(order, start=1):
        if action in tried:
            continue
        tried.add(action)
        if action in by_action:
            return Proposal(by_action[action].action_ids,
                            f"sıra {position}/{len(order)}: {action}")
    return None


class NoAdaptation:
    id = "e0"
    neighbor_based = False

    def propose(self, state: PolicyState) -> Proposal:
        return Proposal.stop("E0: adaptasyon yok (needs §12.1)")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None


class FixedOrder:
    neighbor_based = True

    def __init__(self, policy_id: str, order: Sequence[str]) -> None:
        self.id = policy_id
        self.order = tuple(order)
        self._tried: set[str] = set()

    def propose(self, state: PolicyState) -> Proposal:
        return next_in_order(self.order, state, self._tried) or Proposal.stop("sabit sıra tükendi")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None
