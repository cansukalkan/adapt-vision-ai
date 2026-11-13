import pytest

from adapt_vision.agents.llm import LLMError, LLMErrorKind
from adapt_vision.agents.local_llm import LocalHFClient, extract_json
from adapt_vision.agents.models import ModelRouter
from tests.fixtures.experiments import ROOT

MODEL = "Qwen/Qwen2.5-7B-Instruct"
SCHEMA = {"type": "object", "properties": {"a": {"type": "integer"}}, "required": ["a"],
          "additionalProperties": False}


def test_extract_json_strips_fences_and_prose():
    """ADR-012: yerel model şema kısıtlı çözümleme yapmaz; JSON metinden ayıklanır."""
    assert extract_json('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert extract_json('Yanıt: {"a": {"b": 2}} tamam') == '{"a": {"b": 2}}'
    assert extract_json("json yok") == "json yok"


def test_local_client_adds_schema_counts_tokens_and_is_deterministic():
    """ADR-012: sistem öneki sabit; şema kullanıcı mesajına eklenir; token sayımı yereldir."""
    seen = []

    def generate(system, user, max_tokens):
        seen.append((system, user, max_tokens))
        return 'Elbette:\n```json\n{"a": 3}\n```', 120, 9

    client = LocalHFClient(model_name=MODEL, generate=generate, revision="abc123")
    out = client.complete(model=MODEL, system="Sabit sistem.", user="Soru", schema=SCHEMA,
                          max_tokens=256, effort="low")
    assert out.text == '{"a": 3}' and out.model == MODEL and out.stop_reason == "end_turn"
    assert out.usage.input_tokens == 120 and out.usage.output_tokens == 9
    system, user, max_tokens = seen[0]
    assert system == "Sabit sistem." and max_tokens == 256
    assert user.startswith("Soru") and '"additionalProperties": false' in user
    assert client.revision == "abc123"


def test_local_client_rejects_other_models_and_maps_runtime_errors():
    def boom(system, user, max_tokens):
        raise RuntimeError("CUDA out of memory")

    client = LocalHFClient(model_name=MODEL, generate=boom)
    with pytest.raises(LLMError) as err:
        client.complete(model="claude-opus-5-5", system="s", user="u", schema=SCHEMA,
                        max_tokens=1, effort="low")
    assert err.value.kind is LLMErrorKind.FATAL
    with pytest.raises(LLMError) as err:
        client.complete(model=MODEL, system="s", user="u", schema=SCHEMA, max_tokens=1,
                        effort="low")
    assert err.value.kind is LLMErrorKind.FATAL and "RuntimeError" in err.value.message


def test_local_models_config_routes_both_tiers_to_the_open_model():
    """ADR-012: iki kademe de yerel açık model; zincir bitince kural fallback'i."""
    router = ModelRouter.load(ROOT / "configs" / "agents" / "models_local.json")
    assert router.route("reasoning").models == (MODEL,)
    assert router.route("light").models == (MODEL,)
    assert router.config.server_side_fallback is False
