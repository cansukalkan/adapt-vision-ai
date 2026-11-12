"""TPE politikaları: B2 (karma) ve E2 (yalnız model, klasik HPO) (DEC-004 §4; needs §12.1).

Arama uzayı katalogdan türetilir. Her yapılandırma anahtarı için ya "değiştirme" ya da o anahtarı
değiştiren katalog eylemlerinden biri seçilir. B2 böylece diğer politikalarla aynı karma kataloğa
erişir. Koşuda daha önce görülen yapılandırma yeniden koşulmaz; kayıtlı değeri TPE'ye bildirilir.
Art arda `MAX_SAMPLES` örnekte yeni yapılandırma çıkmazsa politika durur. Sampler seed'lidir ve
tek iş parçacığında çalışır; yeniden oynatma aynı öneri dizisini üretir.
"""

from __future__ import annotations

from collections.abc import Sequence

import optuna
from optuna.distributions import CategoricalDistribution
from optuna.trial import Trial, TrialState

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.policy import StepRecord
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.policies.base import PolicyState, Proposal
from adapt_vision.policies.candidates import compose, configurable, ordered

NONE = "none"
MAX_SAMPLES = 50


def search_space(catalog: ActionCatalog, family: ModelFamily,
                 families: Sequence[ActionFamily]) -> dict[str, tuple[str, ...]]:
    space: dict[str, list[str]] = {}
    for action in configurable(catalog, family, families):
        if len(action.changes) != 1:
            raise ValueError(f"{action.id}: TPE uzayı tek anahtarlı eylem gerektirir")
        (key,) = action.changes
        space.setdefault(key, [NONE]).append(action.id)
    return {key: tuple(choices) for key, choices in space.items()}


class TpeSearch:
    neighbor_based = False

    def __init__(self, policy_id: str, families: Sequence[ActionFamily],
                 n_startup_trials: int = 3) -> None:
        self.id = policy_id
        self.families = tuple(families)
        self.n_startup_trials = n_startup_trials
        self.study: optuna.Study | None = None
        self._dists: dict[str, CategoricalDistribution] = {}
        self._pending: Trial | None = None

    def _ensure(self, state: PolicyState) -> optuna.Study:
        if self.study is None:
            optuna.logging.set_verbosity(optuna.logging.WARNING)
            space = search_space(state.catalog, state.spec.family, self.families)
            self._dists = {k: CategoricalDistribution(v) for k, v in space.items()}
            sampler = optuna.samplers.TPESampler(seed=state.spec.seed,
                                                 n_startup_trials=self.n_startup_trials)
            self.study = optuna.create_study(direction="maximize", sampler=sampler)
        return self.study

    def propose(self, state: PolicyState) -> Proposal:
        study = self._ensure(state)
        for _ in range(MAX_SAMPLES):
            trial = study.ask(self._dists)
            ids = ordered([v for v in trial.params.values() if v != NONE], state.catalog)
            key = compose(state.initial, ids, state.catalog).key()
            if key in state.evaluated:
                q = state.evaluated[key]
                if q is None:
                    study.tell(trial, state=TrialState.FAIL)
                else:
                    study.tell(trial, q)
                continue
            self._pending = trial
            return Proposal(ids, f"TPE deneme {trial.number}: {', '.join(ids)}")
        return Proposal.stop(f"TPE: {MAX_SAMPLES} örnekte yeni yapılandırma yok")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        trial, self._pending = self._pending, None
        if trial is None or self.study is None:
            return
        if record is None or record.q_target is None:
            self.study.tell(trial, state=TrialState.FAIL)
        else:
            self.study.tell(trial, record.q_target)
