import json

import pytest

from adapt_vision.agents.advisor import case_advisor
from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.agents.routing import TagGraph
from adapt_vision.evidence.store import EvidenceStore
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.policies.agentic import AdviceRequest
from tests.fixtures.agents import fake_tools
from tests.fixtures.experiments import ROOT

SHA = "a" * 64
GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")


def advisor(mode, tmp_path, **kw):
    store = EvidenceStore(tmp_path / "evidence.db")
    store.ingest(ROOT / "docs" / "protocol.md", source="docs/protocol.md")
    tools = fake_tools(quality="drift", feats=("brightness_mean",), fn=3, fp=1, store=store)
    return case_advisor(mode, category="capsule", target="lighting", seed=0, family="patchcore",
                        tools=tools, graph=GRAPH, out_root=tmp_path, **kw)


def roles_run(case_dir):
    return {json.loads(line)["role"] for line in
            (case_dir / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
            if json.loads(line)["activated"]}


@pytest.mark.parametrize(("mode", "expected"), [
    ("single", {"supervisor", "single_agent"}),
    ("static", {"supervisor", "judge", "data_reliability", "vision_analysis", "failure_analysis",
                "planner"}),
    ("dynamic", {"supervisor", "judge", "data_reliability", "failure_analysis", "planner"}),
])
def test_advisor_modes_set_agent_layout(tmp_path, mode, expected):
    """needs §12.1: B3 tek ajan, B4 statik çok ajan, B5 dinamik çok ajan; plan katalogdan gelir."""
    advise = advisor(mode, tmp_path)
    advice = advise(AdviceRequest(SHA, (), None))
    assert advice.status == "planned" and advice.plan[0] == "d_illum_gain"
    assert roles_run(tmp_path / "case_01") == expected
    advise(AdviceRequest(SHA, ("d_illum_gain",), None))
    assert (tmp_path / "case_02" / "case.json").exists()


def test_single_agent_charges_tokens_to_policy_ledger(tmp_path):
    """B3'ün tek LLM çağrısı politika bütçesinden düşülür; bütçe yetmezse kural fallback'i."""
    from adapt_vision.agents.llm import LLMResponse
    from adapt_vision.domain.agents import LLMUsage
    from tests.fixtures.agents import Scripted

    reply = json.dumps({"candidates": [{"action_id": "d_resize_320", "rationale": "keskinlik"}]})
    model = "Qwen/Qwen2.5-7B-Instruct"
    client = Scripted({model: [LLMResponse(reply, LLMUsage(input_tokens=900, output_tokens=40),
                                           model, "end_turn")]})
    gateway = LLMGateway(client, ModelRouter.load(ROOT / "configs" / "agents" /
                                                  "models_local.json"),
                         PromptRegistry(ROOT / "configs" / "prompts"))
    ledger = BudgetLedger({"wall_seconds": 7200.0, "llm_input_tokens": 60000.0,
                           "llm_output_tokens": 60000.0})
    advice = advisor("single", tmp_path, gateway=gateway)(AdviceRequest(SHA, (), ledger))
    assert advice.plan == ("d_resize_320",)
    assert ledger.spent["llm_input_tokens"] == 900 and ledger.spent["llm_output_tokens"] == 40
    assert "Kategori: capsule" in client.calls[0][1]

    tight = BudgetLedger({"wall_seconds": 7200.0, "llm_input_tokens": 10.0,
                          "llm_output_tokens": 10.0})
    fallback = advisor("single", tmp_path / "t", gateway=gateway)(AdviceRequest(SHA, (), tight))
    assert fallback.plan[0] == "d_illum_gain" and tight.spent["llm_input_tokens"] == 0


def test_unknown_mode_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        advisor("solo", tmp_path)
