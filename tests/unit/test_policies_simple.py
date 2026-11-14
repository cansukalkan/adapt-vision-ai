import pytest

pytest.importorskip("anomalib")

from adapt_vision.domain.policy import PolicyRunSpec  # noqa: E402
from adapt_vision.execution.catalog import catalog_sha256, initial_config  # noqa: E402
from adapt_vision.policies.base import PolicyState  # noqa: E402
from adapt_vision.policies.candidates import neighbors  # noqa: E402
from adapt_vision.policies.fixed import B0_ORDER, E1_ORDER, FixedOrder, NoAdaptation  # noqa: E402
from adapt_vision.policies.random_search import RandomSearch  # noqa: E402
from tests.fixtures.experiments import CATALOG  # noqa: E402


def state(policy_id, seed=0, incumbent=()):
    spec = PolicyRunSpec(policy_id=policy_id, family="patchcore", category="capsule",
                         target="lighting", seed=seed, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"wall_seconds": 7200.0})
    init = initial_config("patchcore")
    s = PolicyState(spec=spec, catalog=CATALOG, initial=init, incumbent_ids=incumbent,
                    incumbent_q=0.8, evaluated={init.key(): 0.8})
    s.candidates = neighbors(init, incumbent, CATALOG, s.evaluated)
    return s


def test_e0_stops_without_adaptation():
    """needs §12.1 E0: adaptasyon yok."""
    p = NoAdaptation()
    assert p.id == "e0" and not p.neighbor_based and p.propose(state("e0")).is_stop


def test_fixed_orders_follow_dec004_and_skip_unavailable():
    """DEC-004 §4: B0 karma dönüşümlü sıra; E1 yalnız veri eylemleri."""
    assert B0_ORDER[:2] == ("d_illum_gain", "m_pc_coreset_010")
    assert all(a.startswith("d_") for a in E1_ORDER)
    p, s = FixedOrder("b0", B0_ORDER), state("b0")
    assert p.propose(s).action_ids == ("d_illum_gain",)
    s.candidates = [c for c in s.candidates if c.action != "m_pc_coreset_010"]  # bütçeye sığmıyor
    assert p.propose(s).action_ids == ("d_illum_flatfield",)
    e1, s1, picked = FixedOrder("e1", E1_ORDER), state("e1"), []
    while not (prop := e1.propose(s1)).is_stop:
        picked.append(prop.action_ids[0])
    assert picked == list(E1_ORDER)


def test_random_search_is_seeded_by_seed_and_step():
    """DEC-004 §4 B1: (seed, adım) tohumlu eşit olasılıklı seçim; yeniden oynatmada aynı."""
    picks = [RandomSearch().propose(state("b1", seed=s)).action_ids for s in range(6)]
    assert picks == [RandomSearch().propose(state("b1", seed=s)).action_ids for s in range(6)]
    assert len(set(picks)) > 1
    assert set(picks) <= {c.action_ids for c in state("b1").candidates}
