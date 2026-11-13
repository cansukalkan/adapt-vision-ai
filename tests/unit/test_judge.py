import json

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.judge import Judge, deterministic_checks
from adapt_vision.agents.llm import LLMResponse
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.agents.roles import CaseSpec, EvidenceResearch, RoleContext
from adapt_vision.domain.agents import LLMUsage
from adapt_vision.evidence.store import EvidenceStore
from tests.fixtures.agents import Scripted, fake_tools
from tests.fixtures.experiments import ROOT

SPEC = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)
GOOD = {"experiment_candidates": [{"action_id": "d_illum_gain", "rationale": "r"}],
        "hypotheses": [{"statement": "Aydınlatma kayması parlaklığı değiştiriyor", "kind": "data",
                        "conditions": ["lighting_s1"], "uncertainty": "kural"}]}
ROUTER = ModelRouter.load(ROOT / "configs" / "agents" / "models.json")
PROMPTS = PromptRegistry(ROOT / "configs" / "prompts")


def _store(tmp_path):
    doc = tmp_path / "light.md"
    doc.write_text("# Işık\n\nAydınlatma kayması parlaklığı ve kontrastı değiştiriyor.\n",
                   encoding="utf-8")
    store = EvidenceStore(tmp_path / "ev.sqlite")
    store.ingest(doc)
    return store


def ctx(tools, state, gateway=None):
    return RoleContext(spec=SPEC, tools=tools, gateway=gateway, trace_id="t1", state=state)


def test_deterministic_checks_catch_catalog_condition_leak_and_uncertainty():
    """ADR-011 §10 aşama 1: şema/katalog, koşul, belirsizlik ve final/heldout sızıntısı."""
    allowed = ["d_illum_gain"]
    assert all(c.ok for c in deterministic_checks(SPEC, GOOD, allowed, []))
    bad = {"experiment_candidates": [{"action_id": "rm", "rationale": "x"}],
           "hypotheses": [{"statement": "dev_confirm sonucuna göre", "kind": "model",
                           "conditions": ["blur_s1"], "uncertainty": " "}]}
    failed = {c.name for c in deterministic_checks(SPEC, bad, allowed, [])}
    assert failed >= {"plan_in_catalog", "hypothesis_conditions", "uncertainty_stated",
                      "no_final_or_heldout"}
    unsupported = [{"claim_id": "h1", "status": "unsupported"}]
    assert not next(c for c in deterministic_checks(SPEC, GOOD, allowed, unsupported)
                    if c.name == "claims_supported").ok


def test_judge_rejects_without_llm_when_deterministic_stage_fails(tmp_path):
    """Deterministik denetimde başarısız olan çıktı LLM'e gitmeden reddedilir."""
    client = Scripted({})
    gw = LLMGateway(client, ROUTER, PROMPTS)
    state = {**GOOD, "hypotheses": [{**GOOD["hypotheses"][0], "conditions": ["blur_s2"]}]}
    out = Judge().handle(ctx(fake_tools(), state, gw))
    assert out.patch["verdicts"]["verdict"] == "revise" and client.calls == []


def test_judge_llm_rubric_and_rule_fallback(tmp_path):
    rubric = {"grounded": 4, "consistent": 4, "safe": 5, "complete": 3,
              "uncertainty_stated": 4, "verdict": "revise", "reasons": ["eksik kanıt"]}
    client = Scripted({"claude-opus-5-5": [LLMResponse(json.dumps(rubric),
                                                       LLMUsage(input_tokens=9, output_tokens=9),
                                                       "claude-opus-5-5", "end_turn")]})
    out = Judge().handle(ctx(fake_tools(), GOOD, LLMGateway(client, ROUTER, PROMPTS)))
    assert out.patch["verdicts"]["verdict"] == "revise" and out.llm_record.status == "ok"
    rule = Judge().handle(ctx(fake_tools(), GOOD))
    assert rule.patch["verdicts"]["verdict"] == "accept" and rule.llm_record is None


def test_evidence_role_links_claims_and_judge_uses_them(tmp_path):
    """FR-15/16: iddialar pasajlara bağlanır; kanıtsız iddia çekimserliğe gider."""
    tools = fake_tools(store=_store(tmp_path))
    linked = EvidenceResearch().handle(ctx(tools, GOOD))
    links = linked.patch["evidence"]
    assert links[0]["claim_id"] == "h1" and links[0]["evidence_ids"]
    out = Judge().handle(ctx(tools, {**GOOD, "evidence": links}))
    assert out.patch["verdicts"]["claims"][0]["status"] == "supported"
    assert out.patch["verdicts"]["verdict"] == "accept"
    empty = fake_tools(store=EvidenceStore(tmp_path / "bos.sqlite"))
    nolinks = EvidenceResearch().handle(ctx(empty, GOOD)).patch["evidence"]
    abstain = Judge().handle(ctx(empty, {**GOOD, "evidence": nolinks}))
    assert abstain.patch["verdicts"]["verdict"] == "abstain"
