import pytest
from pydantic import ValidationError

from adapt_vision.agents.routing import CaseFacts, TagGraph, TagGraphSpec, derive_signals
from adapt_vision.domain.agents import AgentCard
from tests.fixtures.experiments import ROOT

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
CARDS = [AgentCard(id=f"{role}.v1", role=role, version="1", tier="none", capabilities=caps,
                   input_schema="x", output_schema="y") for role, caps in [
    ("supervisor", ("orchestrate.route",)),
    ("data_reliability", ("quality.drift", "quality.profile")),
    ("vision_analysis", ("vision.heatmap", "vision.score")),
    ("failure_analysis", ("failure.fp_fn", "failure.hypothesis")),
    ("planner", ("plan.experiment",)),
    ("evidence_research", ("evidence.retrieval",)),
    ("maintenance_support", ("maintenance.priority",)),
    ("judge", ("validate.claim", "validate.schema")),
]]


def test_repo_graph_limits_roles_and_permits_only_declared_edges():
    """needs §10.1: vaka başına en fazla 6 rol; ADR-011 §8: kenarlar izinli aktarımlardır."""
    assert GRAPH.spec.max_roles == 6 and GRAPH.spec.always == ("supervisor", "judge")
    assert GRAPH.allows("supervisor", "data_reliability")
    assert GRAPH.allows("planner", "dbade") and not GRAPH.allows("runner", "planner")


def test_signals_are_derived_deterministically_from_facts():
    """ADR-011 §8: sinyaller vaka durumundan kodla çıkarılır."""
    assert derive_signals(CaseFacts()) == {"clean_case"}
    assert derive_signals(CaseFacts(quality_status="drift", false_negatives=1)) == {
        "quality_flag", "dev_failure"}
    assert derive_signals(CaseFacts(report_requested=True)) == {"evidence_gap"}
    assert derive_signals(CaseFacts(tool_conflict=True)) == {"tool_conflict"}


def test_activation_is_dynamic_with_reasons_and_differs_by_scenario():
    """needs §10.1 / S4 çıkış kapısı: farklı senaryolarda farklı yönlendirme; gerekçe kaydı."""
    clean = GRAPH.activate(derive_signals(CaseFacts()), CARDS)
    assert clean.active == ("supervisor.v1", "judge.v1", "vision_analysis.v1")
    assert "gerekli yetenek yok" in clean.skipped["planner.v1"]
    quality = GRAPH.activate(derive_signals(CaseFacts(quality_status="drift")), CARDS)
    assert quality.active == ("supervisor.v1", "judge.v1", "data_reliability.v1",
                              "planner.v1")
    failure = GRAPH.activate(derive_signals(CaseFacts(false_negatives=2)), CARDS)
    assert failure.active == ("supervisor.v1", "judge.v1", "failure_analysis.v1",
                              "planner.v1")
    assert len({clean.active, quality.active, failure.active}) == 3
    assert "quality.drift" in quality.reasons["data_reliability.v1"]


def test_static_ablation_activates_everyone_up_to_role_limit():
    """needs §12.3 'dinamik routing yok' ablation'ı; sınır yine 6."""
    static = GRAPH.activate(frozenset({"clean_case"}), CARDS, static=True)
    assert len(static.active) == 6 and static.active[:2] == ("supervisor.v1", "judge.v1")
    assert all("rol sınırı" in r for r in static.skipped.values()) and len(static.skipped) == 2


def test_spec_rejects_unknown_signals_and_capabilities():
    base = {"version": "t", "always": ["supervisor"], "edges": [],
            "signals": {"clean_case": ["vision.score"]}}
    TagGraphSpec.model_validate(base)
    with pytest.raises(ValidationError):
        TagGraphSpec.model_validate({**base, "signals": {"weird": ["vision.score"]}})
    with pytest.raises(ValidationError):
        TagGraphSpec.model_validate({**base, "signals": {"clean_case": ["vision.magic"]}})
