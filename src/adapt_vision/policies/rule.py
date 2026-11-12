"""B6: LLM'siz kural tabanlı data/model yönlendirici (DEC-004 §4; needs §12.1).

Önce `a_quality_profile` ile göreli drift sinyali alınır (DEC-004 §1). Sürüklenen özellik
ailesine göre eylem sırası kurulur; ardından kalan eylemler B0 sırasıyla denenir. B6, kalite
sinyalinin LLM olmadan ne kadar katkı sağladığını ölçen referanstır.
"""

from __future__ import annotations

from adapt_vision.domain.policy import QualitySignal, StepRecord
from adapt_vision.policies.base import PolicyState, Proposal
from adapt_vision.policies.fixed import B0_ORDER, next_in_order

QUALITY_ACTION = "a_quality_profile"
PHOTOMETRIC = frozenset({"brightness_mean", "contrast_std", "clipped_fraction"})
SHARPNESS = frozenset({"blur_laplacian_var"})
ILLUMINATION_ACTIONS = ("d_illum_gain", "d_illum_flatfield")
SHARPNESS_ACTIONS = ("d_resize_320", "d_aug_photometric")
MODEL_ACTIONS = ("m_pc_coreset_025", "m_pc_neighbors_3", "m_pc_coreset_001")


def rule_order(signal: QualitySignal) -> tuple[str, ...]:
    drifted = set(signal.drifted_features) if signal.status == "drift" else set()
    first: list[str] = []
    if drifted & PHOTOMETRIC:
        first += ILLUMINATION_ACTIONS
    if drifted & SHARPNESS:
        first += SHARPNESS_ACTIONS
    if not first:
        first += MODEL_ACTIONS
    return tuple(dict.fromkeys([*first, *B0_ORDER]))


class RuleBased:
    id = "b6"
    neighbor_based = True

    def __init__(self) -> None:
        self._tried: set[str] = set()

    def propose(self, state: PolicyState) -> Proposal:
        if state.quality is None:
            return Proposal((QUALITY_ACTION,), "kalite sinyali alınıyor (DEC-004 §1)")
        proposal = next_in_order(rule_order(state.quality), state, self._tried)
        if proposal is None:
            return Proposal.stop("kural listesi tükendi")
        drifted = ",".join(state.quality.drifted_features) or "-"
        return Proposal(proposal.action_ids,
                        f"kural: sinyal={state.quality.status} [{drifted}] → {proposal.rationale}")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None
