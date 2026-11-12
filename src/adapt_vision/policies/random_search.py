"""B1: bütçe kontrollü rastgele arama (DEC-004 §4; needs §12.1).

Uygun adaylar arasından eşit olasılıkla seçer. RNG her adımda (seed, adım) ile yeniden kurulur;
böylece kopmadan sonra yeniden oynatma aynı seçimleri üretir.
"""

from __future__ import annotations

import numpy as np

from adapt_vision.domain.policy import StepRecord
from adapt_vision.policies.base import PolicyState, Proposal


class RandomSearch:
    id = "b1"
    neighbor_based = True

    def propose(self, state: PolicyState) -> Proposal:
        rng = np.random.default_rng([state.spec.seed, state.step])
        choice = state.candidates[int(rng.integers(len(state.candidates)))]
        return Proposal(choice.action_ids,
                        f"rastgele: {choice.action} ({len(state.candidates)} uygun aday)")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None
