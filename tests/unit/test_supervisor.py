import json

import pytest

from adapt_vision.agents.roles import CaseSpec, default_roles
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.supervisor import run_case
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.storage.events import EventLog
from tests.fixtures.agents import fake_tools
from tests.fixtures.experiments import ROOT

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
SPEC = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)


def run(out, tools_kw=None, **kw):
    log = EventLog(out / "trace.jsonl")
    tools = fake_tools(log=log, **(tools_kw or {}))
    return run_case(SPEC, roles=default_roles(), tools=tools, graph=GRAPH, out_dir=out,
                    log=log, **kw), log


def test_three_scenarios_route_differently(tmp_path):
    """S4 çıkış kapısı (needs §22 H8): farklı senaryolarda en az 3 farklı yönlendirme izi."""
    clean, _ = run(tmp_path / "clean")
    quality, _ = run(tmp_path / "quality", {"quality": "drift", "feats": ("brightness_mean",)})
    failure, _ = run(tmp_path / "failure", {"fn": 2})
    assert clean.activation.active == ("supervisor.v1", "vision_analysis.v1")
    assert clean.state["status"] == "no_action" and clean.state["plan"] == []
    assert quality.activation.active == ("supervisor.v1", "data_reliability.v1", "planner.v1")
    assert quality.state["plan"][0] == "d_illum_gain"
    assert failure.activation.active == ("supervisor.v1", "failure_analysis.v1", "planner.v1")
    assert failure.state["plan"][0] == "m_pc_coreset_010"
    assert len({clean.activation.active, quality.activation.active,
                failure.activation.active}) == 3


def test_trace_records_every_decision_handoff_and_skip(tmp_path):
    """needs §10.1: her karar, çağrılmayan alternatif ve gerekçesi kaydedilir; A2A aktarımı."""
    res, log = run(tmp_path, {"quality": "drift", "feats": ("blur_laplacian_var",), "fn": 1})
    assert set(res.signals) == {"quality_flag", "dev_failure"}
    active = {d.agent_id for d in res.decisions if d.activated}
    assert active == {"supervisor.v1", "data_reliability.v1", "failure_analysis.v1",
                      "planner.v1"}
    skipped = [d for d in res.decisions if not d.activated]
    assert [d.agent_id for d in skipped] == ["vision_analysis.v1",
                                             "evidence_research.v1"]
    assert skipped[0].reason == "gerekli yetenek yok"
    sup = next(d for d in res.decisions if d.agent_id == "supervisor.v1")
    assert sup.alternatives == ("evidence_research.v1", "vision_analysis.v1")
    assert sup.output["status"] == "planned"
    assert res.state["plan"][0] == "d_resize_320"
    events = log.read_all()
    senders = [(e.attributes["sender"], e.attributes["recipient"]) for e in events
               if e.event_type == "a2a.message"]
    assert ("failure_analysis.v1", "planner.v1") in senders
    assert {e.event_type for e in events} == {"a2a.message", "tool.call"}
    lines = (tmp_path / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == len(res.decisions)
    saved = json.loads((tmp_path / "case_state.json").read_text(encoding="utf-8"))
    assert saved["version"] == res.state_version and saved["state"]["plan"] == res.state["plan"]
    case = json.loads((tmp_path / "case.json").read_text(encoding="utf-8"))
    assert case["case_id"] == res.case_id and case["signals"] == list(res.signals)


def test_static_ablation_runs_every_registered_role(tmp_path):
    """needs §12.3: 'dinamik routing yok' aynı rolleri her döngüde çalıştırır."""
    res, _ = run(tmp_path, static=True)
    assert len(res.activation.active) == 6 and not res.activation.skipped


def test_missing_incumbent_evidence_stops_the_case(tmp_path):
    with pytest.raises(AdaptError) as err:
        run(tmp_path, {"evidence": False})
    assert err.value.code is ErrorCode.INSUFFICIENT_EVIDENCE
