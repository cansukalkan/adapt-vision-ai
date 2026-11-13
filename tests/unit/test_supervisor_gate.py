from adapt_vision.agents.judge import Judge
from adapt_vision.agents.roles import CaseSpec, RoleOutput, call_tool, default_roles, make_card
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.security import KeyStore
from adapt_vision.agents.supervisor import SUPERVISOR, SecurityContext, run_case
from adapt_vision.storage.events import EventLog
from tests.fixtures.agents import fake_tools
from tests.fixtures.experiments import ROOT

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
SPEC = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)


class StrayFailure:
    """Hedef dışı koşula atıf yapan sahte hata analizi (Judge'ın yakalaması gerekir)."""

    card = make_card("failure_analysis", ("failure.fp_fn", "failure.hypothesis"), "none", "x",
                     "y")

    def handle(self, ctx):
        return RoleOutput({"hypotheses": [{"statement": "blur", "kind": "model",
                                           "conditions": ["blur_s1"], "uncertainty": "x"}]},
                          "sahte")


def run(out, *, roles=None, tools=None, **kw):
    log = EventLog(out / "trace.jsonl")
    return run_case(SPEC, roles=roles or default_roles(), tools=tools or fake_tools(fn=2),
                    graph=GRAPH, out_dir=out, log=log, **kw)


def test_judge_gate_accepts_valid_plan_and_blocks_invalid_one(tmp_path):
    """ADR-011 §10: Judge her döngüde açık kapıdır; geçersiz çıktı planı düşürür."""
    ok = run(tmp_path / "ok", judge=Judge())
    assert "judge.v1" in ok.activation.active and ok.state["status"] == "planned"
    assert ok.state["verdicts"]["verdict"] == "accept" and ok.state["plan"]
    roles = {**default_roles(), "failure_analysis": StrayFailure()}
    bad = run(tmp_path / "bad", roles=roles, judge=Judge())
    assert bad.state["status"] == "judge_revise" and bad.state["plan"] == []
    judge_decision = next(d for d in bad.decisions if d.agent_id == "judge.v1")
    assert judge_decision.activated and "revise" in judge_decision.reason


def test_no_judge_is_the_validator_ablation(tmp_path):
    """needs §12.3: 'kanıt doğrulayıcı yok' ablation'ı."""
    res = run(tmp_path, judge=None)
    assert all(d.agent_id != "judge.v1" for d in res.decisions)
    assert res.state["status"] == "planned"


def test_secure_case_signs_messages_and_scopes_tool_tokens(tmp_path):
    """PB-49: imzasız mesaj ve tokensız araç çağrısı reddedilir; güvenli vaka çalışır."""
    tools = fake_tools(fn=2)
    res = run(tmp_path, tools=tools, judge=Judge(),
              security=SecurityContext(KeyStore(tmp_path / "keys")))
    assert res.state["status"] == "planned"
    unsigned = call_tool(tools, SUPERVISOR, "experiment_summary",
                         {"category": "capsule", "seed": 0, "config_key": "a" * 64}, "t1")
    assert not unsigned.ok and unsigned.error["code"] == "PERMISSION_DENIED"
