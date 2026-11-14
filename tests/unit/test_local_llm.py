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


class FakeLlama:
    def __init__(self, content='{"a": 4}', finish="stop", error=None):
        self.content, self.finish, self.error, self.calls = content, finish, error, []

    def create_chat_completion(self, **kw):
        self.calls.append(kw)
        if self.error:
            raise self.error
        return {"choices": [{"message": {"content": self.content}, "finish_reason": self.finish}],
                "usage": {"prompt_tokens": 210, "completion_tokens": 7}}


def test_llama_cpp_client_constrains_to_schema_and_counts_tokens(tmp_path):
    """DEC-006: GGUF + llama.cpp; şema dilbilgisiyle kısıtlanır, açgözlü ve seed'li çözümleme."""
    from adapt_vision.agents.local_llm import LlamaCppClient

    fake = FakeLlama()
    client = LlamaCppClient(model_name="qwen-3b", model_path=tmp_path / "m.gguf", llama=fake)
    out = client.complete(model="qwen-3b", system="S", user="U", schema=SCHEMA, max_tokens=64,
                          effort="low")
    assert out.text == '{"a": 4}' and out.usage.input_tokens == 210
    call = fake.calls[0]
    assert call["response_format"] == {"type": "json_object", "schema": SCHEMA}
    assert call["temperature"] == 0.0 and call["seed"] == 0 and call["max_tokens"] == 64
    assert call["messages"][0] == {"role": "system", "content": "S"}
    truncated = LlamaCppClient(model_name="qwen-3b", model_path=tmp_path / "m.gguf",
                               llama=FakeLlama(finish="length"))
    assert truncated.complete(model="qwen-3b", system="S", user="U", schema=SCHEMA,
                              max_tokens=8, effort="low").stop_reason == "max_tokens"
    with pytest.raises(LLMError):
        client.complete(model="other", system="S", user="U", schema=SCHEMA, max_tokens=8,
                        effort="low")
    broken = LlamaCppClient(model_name="qwen-3b", model_path=tmp_path / "m.gguf",
                            llama=FakeLlama(error=RuntimeError("ctx")))
    with pytest.raises(LLMError) as err:
        broken.complete(model="qwen-3b", system="S", user="U", schema=SCHEMA, max_tokens=8,
                        effort="low")
    assert err.value.kind is LLMErrorKind.FATAL


def test_llama_cpp_client_refuses_unpinned_weights(tmp_path):
    from adapt_vision.agents.local_llm import LlamaCppClient, sha256_of

    weights = tmp_path / "m.gguf"
    weights.write_bytes(b"gguf")
    assert len(sha256_of(weights)) == 64
    client = LlamaCppClient(model_name="qwen-3b", model_path=weights, revision="0" * 64)
    with pytest.raises(LLMError):
        client.complete(model="qwen-3b", system="S", user="U", schema=SCHEMA, max_tokens=8,
                        effort="low")
