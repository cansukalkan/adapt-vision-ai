import pytest
from pydantic import ValidationError

from adapt_vision.agents.models import ModelRouter, ModelsConfig
from tests.fixtures.experiments import ROOT

BASE = {"version": "t", "tiers": {"reasoning": ["a", "b"], "light": ["b"]},
        "effort": {"reasoning": "medium", "light": "low"},
        "max_output_tokens": {"reasoning": 100, "light": 50}}


def test_repo_config_routes_tiers_to_model_chains():
    """ADR-009 §2 kademeler; ADR-011 §3 sıralı model zinciri."""
    router = ModelRouter.load(ROOT / "configs" / "agents" / "models.json")
    reasoning = router.route("reasoning")
    assert reasoning.models == ("claude-opus-5-5", "claude-sonnet-5-5")
    assert router.route("light").models == ("claude-sonnet-5-5", "claude-haiku-5-5")
    assert router.route("light").effort == "low" and router.config.server_side_fallback
    with pytest.raises(ValueError):
        router.route("none")


@pytest.mark.parametrize("patch", [
    {"tiers": {"reasoning": ["a"]}},
    {"tiers": {"reasoning": ["a", "a"], "light": ["b"]}},
    {"effort": {"reasoning": "extreme", "light": "low"}},
])
def test_config_requires_complete_valid_tiers(patch):
    with pytest.raises(ValidationError):
        ModelsConfig.model_validate({**BASE, **patch})
