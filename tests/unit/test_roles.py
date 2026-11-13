import json

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.llm import LLMResponse
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.agents.roles import (
    CaseSpec,
    DataReliability,
    FailureAnalysis,
    Planner,
    RoleContext,
    default_roles,
)
from adapt_vision.domain.agents import LLMUsage
from tests.fixtures.agents import Scripted, fake_tools
from tests.fixtures.experiments import ROOT

SPEC = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)
PROMPTS = PromptRegistry(ROOT / "configs" / "prompts")
ROUTER = ModelRouter.load(ROOT / "configs" / "agents" / "models.json")
DRIFT = {"quality": "drift", "feats": ("brightness_mean",)}


def ctx(tools, *, gateway=None, state=None):
    return RoleContext(spec=SPEC, tools=tools, gateway=gateway, trace_id="t1",
                       state=state or {})


def reply(payload, model="claude-opus-5-5"):
    return LLMResponse(json.dumps(payload), LLMUsage(input_tokens=50, output_tokens=20), model,
                       "end_turn")


def test_repo_prompts_render_with_role_variables():
    """ADR-011 §3: sürümlü promptlar; rollerin verdiği değişkenlerle birebir."""
    assert PROMPTS.get("failure_analysis.hypotheses").variables == {
        "category", "target", "summary", "quality"}
    assert PROMPTS.get("planner.candidates").variables == {
        "target", "quality", "hypotheses", "catalog"}
    assert set(default_roles()) == {"data_reliability", "vision_analysis", "failure_analysis",
                                    "evidence_research", "planner"}


def test_data_reliability_reports_relative_drift():
    out = DataReliability().handle(ctx(fake_tools(**DRIFT)))
    assert out.patch["quality_findings"]["status"] == "drift" and len(out.tool_call_ids) == 1
    assert "brightness_mean" in out.rationale


def test_failure_analysis_rule_fallback_separates_data_and_model_hypotheses():
    """needs §10: veri/model ayrımı kesin teşhis değildir; iki aile de aday olabilir."""
    state = {"quality_findings": {"status": "drift", "drifted_features": ["brightness_mean"]}}
    out = FailureAnalysis().handle(ctx(fake_tools(fn=2), state=state))
    kinds = [h["kind"] for h in out.patch["hypotheses"]]
    assert kinds == ["data", "model"] and out.llm_record is None
    assert all(h["uncertainty"] for h in out.patch["hypotheses"])


def test_planner_rule_fallback_follows_quality_signal_and_catalog():
    state = {"quality_findings": {"schema_version": "1.0", "target": "lighting",
                                  "status": "drift", "drifted_features": ["brightness_mean"],
                                  "per_condition": {}, "n_images": 53}}
    out = Planner().handle(ctx(fake_tools(), state=state))
    ids = [c["action_id"] for c in out.patch["experiment_candidates"]]
    assert ids[:2] == ["d_illum_gain", "d_illum_flatfield"] and len(ids) == 3


def test_planner_llm_choice_is_constrained_to_catalog():
    """needs §10: serbest öneri yürütülmez; şema enum + kod süzgeci; uydurma → kural fallback."""
    good = Scripted({"claude-opus-5-5": [reply({"candidates": [
        {"action_id": "m_pc_neighbors_3", "rationale": "komşu sayısı"}]})]})
    out = Planner().handle(ctx(fake_tools(), gateway=LLMGateway(good, ROUTER, PROMPTS)))
    assert [c["action_id"] for c in out.patch["experiment_candidates"]] == ["m_pc_neighbors_3"]
    assert out.llm_record.status == "ok"
    enum = good.calls[0][2]["$defs"]["PlannedAction"]["properties"]["action_id"]["enum"]
    assert "m_pc_neighbors_3" in enum and "a_quality_profile" not in enum
    fake = reply({"candidates": [{"action_id": "rm -rf /", "rationale": "x"}]})
    bad = Scripted({"claude-opus-5-5": [fake, fake], "claude-sonnet-5-5": [fake, fake]})
    out = Planner().handle(ctx(fake_tools(), gateway=LLMGateway(bad, ROUTER, PROMPTS)))
    assert out.llm_record.status == "rule_fallback"
    assert all(c["action_id"] != "rm -rf /" for c in out.patch["experiment_candidates"])
