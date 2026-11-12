from types import SimpleNamespace

import pytest

from adapt_vision.agents.llm import (
    FALLBACK_BETA,
    AnthropicClient,
    LLMError,
    LLMErrorKind,
    LLMResponse,
    ReplayClient,
)
from adapt_vision.domain.agents import LLMUsage

anthropic = pytest.importorskip("anthropic")
httpx2 = pytest.importorskip("httpx2")

REQ = {"model": "claude-opus-5-5", "system": "Sabit sistem.", "user": "Soru",
       "schema": {"type": "object", "properties": {}, "additionalProperties": False},
       "max_tokens": 100, "effort": "medium"}


def _resp(text='{"a": 1}', stop="end_turn", model="claude-opus-5-5"):
    usage = SimpleNamespace(input_tokens=10, output_tokens=5, cache_read_input_tokens=3,
                            cache_creation_input_tokens=None)
    return SimpleNamespace(content=[SimpleNamespace(type="thinking", thinking=""),
                                    SimpleNamespace(type="text", text=text)],
                           stop_reason=stop, model=model, usage=usage,
                           stop_details=SimpleNamespace(category="cyber"))


class FakeSDK:
    def __init__(self, behaviour):
        self.behaviour, self.calls = behaviour, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.behaviour, Exception):
            raise self.behaviour
        return self.behaviour


def _status_error(cls, code):
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("hata", response=httpx2.Response(code, request=request), body=None)


def test_request_shape_caches_system_and_binds_json_schema():
    """ADR-011 §3/§5: sabit sistem öneki önbellekte; çıktı JSON şemasına bağlı; yedek beta."""
    sdk = FakeSDK(_resp())
    out = AnthropicClient(sdk).complete(**REQ)
    call = sdk.calls[0]
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert call["output_config"] == {"effort": "medium",
                                     "format": {"type": "json_schema", "schema": REQ["schema"]}}
    assert call["betas"] == [FALLBACK_BETA] and call["fallbacks"] == "default"
    assert out.text == '{"a": 1}' and out.model == "claude-opus-5-5"
    assert out.usage == LLMUsage(input_tokens=10, output_tokens=5, cache_read_tokens=3)
    plain = FakeSDK(_resp())
    AnthropicClient(plain, server_side_fallback=False).complete(**REQ)
    assert "betas" not in plain.calls[0] and "fallbacks" not in plain.calls[0]


@pytest.mark.parametrize(("behaviour", "kind"), [
    (_resp(stop="refusal"), LLMErrorKind.REFUSAL),
    (lambda: _status_error(anthropic.RateLimitError, 429), LLMErrorKind.TRANSIENT),
    (lambda: _status_error(anthropic.InternalServerError, 500), LLMErrorKind.TRANSIENT),
    (lambda: _status_error(anthropic.BadRequestError, 400), LLMErrorKind.FATAL),
    (lambda: anthropic.APIConnectionError(request=httpx2.Request("POST", "https://x")),
     LLMErrorKind.TRANSIENT),
])
def test_errors_map_to_retry_classes_without_leaking_bodies(behaviour, kind):
    """ADR-011 §3: geçici / red / kalıcı ayrımı; NFR-09: mesajda gövde ya da anahtar yok."""
    sdk = FakeSDK(behaviour() if callable(behaviour) else behaviour)
    with pytest.raises(LLMError) as err:
        AnthropicClient(sdk).complete(**REQ)
    assert err.value.kind is kind and "hata" not in err.value.message


class CountingClient:
    def __init__(self):
        self.calls = 0

    def complete(self, **request):
        self.calls += 1
        return LLMResponse('{"a": 1}', LLMUsage(input_tokens=4, output_tokens=2),
                           request["model"], "end_turn")


def test_replay_records_once_then_replays_without_inner(tmp_path):
    """R12: kayıtlı yanıtla yeniden üretim; kayıt yoksa sessizce çağrı yapılmaz."""
    inner = CountingClient()
    first = ReplayClient(tmp_path, inner).complete(**REQ)
    again = ReplayClient(tmp_path).complete(**REQ)
    assert inner.calls == 1 and again == first
    with pytest.raises(LLMError) as err:
        ReplayClient(tmp_path).complete(**{**REQ, "user": "başka soru"})
    assert err.value.kind is LLMErrorKind.FATAL
    assert ReplayClient.key(**REQ) != ReplayClient.key(**{**REQ, "schema": {}})
