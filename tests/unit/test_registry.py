import pytest

from adapt_vision.domain.policy import PolicyId
from adapt_vision.interfaces.cli import parse_budget
from adapt_vision.policies.registry import AGENT_POLICIES, POLICY_IDS, build_policy


def test_registry_covers_every_policy_id():
    """DEC-004 §4, DEC-005: E0–E2, B0–B6; B3–B5 ajan danışmanı ister."""
    assert set(POLICY_IDS) == set(PolicyId.__args__)
    for policy_id in POLICY_IDS:
        advisor = (lambda req: None) if policy_id in AGENT_POLICIES else None
        assert build_policy(policy_id, advisor=advisor).id == policy_id
    for policy_id in AGENT_POLICIES:
        with pytest.raises(ValueError, match="danışman"):
            build_policy(policy_id)
    with pytest.raises(ValueError):
        build_policy("b7")


def test_parse_budget():
    assert parse_budget(["gpu_seconds=7200", "wall_seconds=10"]) == {"gpu_seconds": 7200.0,
                                                                    "wall_seconds": 10.0}
    with pytest.raises(ValueError):
        parse_budget(["gpu_seconds"])
