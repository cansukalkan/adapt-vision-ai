import pytest

pytest.importorskip("anomalib")

from optuna.trial import TrialState  # noqa: E402

from adapt_vision.domain.enums import ActionFamily  # noqa: E402
from adapt_vision.domain.policy import PolicyRunSpec, StepRecord  # noqa: E402
from adapt_vision.execution.catalog import catalog_sha256, initial_config  # noqa: E402
from adapt_vision.policies.base import PolicyState  # noqa: E402
from adapt_vision.policies.candidates import compose  # noqa: E402
from adapt_vision.policies.tpe import TpeSearch, search_space  # noqa: E402
from tests.fixtures.experiments import CATALOG  # noqa: E402

D, M = ActionFamily.DATA, ActionFamily.MODEL


def state(policy_id, seed=0):
    spec = PolicyRunSpec(policy_id=policy_id, family="patchcore", category="capsule",
                         target="lighting", seed=seed, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"wall_seconds": 7200.0})
    init = initial_config("patchcore")
    return PolicyState(spec=spec, catalog=CATALOG, initial=init, incumbent_q=0.8,
                       evaluated={init.key(): 0.8})


def feed(policy, s, q_of, limit=20):
    """Önerileri sahte Q ile besler; önerilen eylem kümelerini döndürür."""
    seen = []
    for _ in range(limit):
        prop = policy.propose(s)
        if prop.is_stop:
            break
        key = compose(s.initial, prop.action_ids, CATALOG).key()
        assert key not in s.evaluated, "TPE değerlendirilmiş yapılandırmayı yeniden önerdi"
        q = q_of(prop.action_ids)
        s.evaluated[key] = q
        record = StepRecord(step=s.step, kind="fit", action_ids=prop.action_ids, config_key=key,
                            status="rejected", q_target=q, cost={}, rationale=prop.rationale,
                            incumbent_q=s.incumbent_q, spent_after={})
        s.history.append(record)
        policy.observe(s, prop, record)
        seen.append(prop.action_ids)
    return seen


def test_search_space_is_derived_from_catalog():
    """DEC-004 §4 / needs §12.1: B2 karma uzay, E2 yalnız model; seçenekler katalog eylemleri."""
    mixed = search_space(CATALOG, "patchcore", (D, M))
    assert mixed["preprocess.illumination"] == ("none", "d_illum_gain", "d_illum_flatfield")
    assert mixed["model.coreset_ratio"] == ("none", "m_pc_coreset_005", "m_pc_coreset_010")
    model_only = search_space(CATALOG, "patchcore", (M,))
    assert set(model_only) == {"model.coreset_ratio", "model.num_neighbors"}


def test_tpe_is_deterministic_and_never_repeats_a_config():
    """DEC-004 §3: yeniden oynatma için aynı seed aynı öneri dizisini üretir."""
    def run():
        return feed(TpeSearch("b2", (D, M)), state("b2"), lambda ids: 0.8 + 0.01 * len(ids), 8)

    first = run()
    assert first == run() and len(first) == 8


def test_e2_exhausts_small_model_space_then_stops():
    """E2 uzayı 3 × 2 − 1 = 5 yeni yapılandırma; tükenince durur (MAX_SAMPLES)."""
    seen = feed(TpeSearch("e2", (M,)), state("e2"), lambda ids: 0.8)
    assert len(seen) == len(set(seen)) == 5
    assert all(a.startswith("m_pc_") for ids in seen for a in ids)


def test_unaffordable_proposal_is_told_as_failed():
    p, s = TpeSearch("b2", (D, M)), state("b2")
    prop = p.propose(s)
    p.observe(s, prop, None)
    assert p.study.trials[-1].state is TrialState.FAIL
