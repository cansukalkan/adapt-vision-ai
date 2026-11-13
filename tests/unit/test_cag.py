import json

from pydantic import BaseModel, ConfigDict

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.llm import LLMResponse, ReplayClient
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.domain.agents import LLMUsage
from adapt_vision.execution.budget import BudgetLedger
from tests.fixtures.agents import Scripted
from tests.fixtures.experiments import ROOT

ROUTER = ModelRouter.load(ROOT / "configs" / "agents" / "models_local.json")
MODEL = ROUTER.route("reasoning").models[0]


class Out(BaseModel):
    model_config = ConfigDict(extra="forbid")
    statement: str


def test_cached_response_is_charged_its_virtual_cost(tmp_path):
    """needs §11.4 / ADR-011 §5: önbellek bütçe avantajı sağlamaz; sanal maliyet düşülür."""
    prompt_dir = tmp_path / "prompts" / "judge.verdict"
    prompt_dir.mkdir(parents=True)
    (prompt_dir / "v1.json").write_text(json.dumps({
        "prompt_id": "judge.verdict", "version": "v1", "role": "judge",
        "system": "Sabit önek.", "user": "Soru: $q"}), encoding="utf-8")
    prompts = PromptRegistry(tmp_path / "prompts")
    reply = LLMResponse('{"statement": "ok"}',
                        LLMUsage(input_tokens=40, output_tokens=6, cache_read_tokens=200),
                        MODEL, "end_turn")
    inner = Scripted({MODEL: [reply]})
    spent = []
    for client in (ReplayClient(tmp_path / "replay", inner), ReplayClient(tmp_path / "replay")):
        ledger = BudgetLedger({"llm_input_tokens": 1e6, "llm_output_tokens": 1e6})
        LLMGateway(client, ROUTER, prompts).call(
            role="judge", tier="reasoning", prompt_id="judge.verdict", variables={"q": "x"},
            schema=Out, trace_id="t", ledger=ledger)
        spent.append((ledger.spent["llm_input_tokens"], ledger.spent["llm_output_tokens"]))
    assert len(inner.calls) == 1 and spent == [(240.0, 6.0), (240.0, 6.0)]
