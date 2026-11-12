import pytest

from adapt_vision.domain.policy import PolicyId
from adapt_vision.interfaces.cli import parse_budget
from adapt_vision.policies.registry import POLICY_IDS, build_policy


def test_registry_covers_every_policy_id():
    """DEC-004 §4: E0, E1, E2, B0, B1, B2, B6; B5/B3/B4 S5'te."""
    assert set(POLICY_IDS) == set(PolicyId.__args__)
    for policy_id in POLICY_IDS:
        assert build_policy(policy_id).id == policy_id
    with pytest.raises(ValueError):
        build_policy("b5")


def test_parse_budget():
    assert parse_budget(["gpu_seconds=7200", "wall_seconds=10"]) == {"gpu_seconds": 7200.0,
                                                                    "wall_seconds": 10.0}
    with pytest.raises(ValueError):
        parse_budget(["gpu_seconds"])
