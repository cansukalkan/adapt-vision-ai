"""LLM istemcileri (ADR-005, ADR-009, ADR-011 §3).

`LLMClient` tek bir yapılandırılmış çağrı yapar. Zincir, şema düzeltmesi ve bütçe
`gateway.LLMGateway` içindedir. `AnthropicClient` resmi SDK'yı kullanır:
- sabit sistem öneki prompt önbelleğine işaretlenir;
- çıktı `output_config.format` ile JSON şemasına bağlanır;
- geçici hatada SDK bir kez (geri çekilmeyle) yeniden dener;
- sunucu tarafı yedek (`fallbacks="default"`) açıksa, reddedilen istek sunucuda başka modelde
  yeniden koşar ve yanıtın `model` alanı kaydedilir.

Hata mesajları yalnız sınıf adı ve durum kodu taşır (NFR-09). `ReplayClient` yanıtları içerik
anahtarıyla saklar ve yeniden oynatır (R12: yeniden üretim, testler, API kesintisi).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from adapt_vision.domain.agents import LLMUsage
from adapt_vision.storage.atomic import json_bytes, replace_bytes_atomic
from adapt_vision.storage.hashing import sha256_json

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class LLMErrorKind(StrEnum):
    TRANSIENT = "transient"
    REFUSAL = "refusal"
    FATAL = "fatal"


class LLMError(Exception):
    def __init__(self, kind: LLMErrorKind, message: str) -> None:
        super().__init__(f"{kind.value}: {message}")
        self.kind = kind
        self.message = message


@dataclass(frozen=True)
class LLMResponse:
    text: str
    usage: LLMUsage
    model: str
    stop_reason: str


class LLMClient(Protocol):
    def complete(self, *, model: str, system: str, user: str, schema: Mapping[str, Any],
                 max_tokens: int, effort: str) -> LLMResponse: ...


class AnthropicClient:
    def __init__(self, client: Any = None, *, server_side_fallback: bool = True,
                 timeout: float = 120.0) -> None:
        if client is None:
            import anthropic

            client = anthropic.Anthropic(max_retries=1, timeout=timeout)
        self._client = client
        self.server_side_fallback = server_side_fallback

    def complete(self, *, model: str, system: str, user: str, schema: Mapping[str, Any],
                 max_tokens: int, effort: str) -> LLMResponse:
        import anthropic

        kwargs: dict[str, Any] = {
            "model": model, "max_tokens": max_tokens,
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": user}],
            "output_config": {"effort": effort,
                              "format": {"type": "json_schema", "schema": dict(schema)}},
        }
        try:
            if self.server_side_fallback:
                resp = self._client.beta.messages.create(betas=[FALLBACK_BETA],
                                                         fallbacks="default", **kwargs)
            else:
                resp = self._client.messages.create(**kwargs)
        except (anthropic.RateLimitError, anthropic.APIConnectionError) as exc:
            raise LLMError(LLMErrorKind.TRANSIENT, type(exc).__name__) from exc
        except anthropic.APIStatusError as exc:
            kind = LLMErrorKind.TRANSIENT if exc.status_code >= 500 else LLMErrorKind.FATAL
            raise LLMError(kind, f"{type(exc).__name__} {exc.status_code}") from exc
        if resp.stop_reason == "refusal":
            details = getattr(resp, "stop_details", None)
            raise LLMError(LLMErrorKind.REFUSAL, f"kategori={getattr(details, 'category', None)}")
        text = "".join(block.text for block in resp.content if block.type == "text")
        u = resp.usage
        usage = LLMUsage(input_tokens=u.input_tokens, output_tokens=u.output_tokens,
                         cache_read_tokens=getattr(u, "cache_read_input_tokens", None) or 0,
                         cache_write_tokens=getattr(u, "cache_creation_input_tokens", None) or 0)
        return LLMResponse(text, usage, str(resp.model), str(resp.stop_reason))


class ReplayClient:
    def __init__(self, root: Path, inner: LLMClient | None = None) -> None:
        self.root = root
        self.inner = inner

    @staticmethod
    def key(**request: Any) -> str:
        return sha256_json(request)

    def complete(self, *, model: str, system: str, user: str, schema: Mapping[str, Any],
                 max_tokens: int, effort: str) -> LLMResponse:
        request = {"model": model, "system": system, "user": user, "schema": dict(schema),
                   "max_tokens": max_tokens, "effort": effort}
        path = self.root / f"{self.key(**request)}.json"
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            return LLMResponse(saved["text"], LLMUsage.model_validate(saved["usage"]),
                               saved["model"], saved["stop_reason"])
        if self.inner is None:
            raise LLMError(LLMErrorKind.FATAL, f"kayıtlı yanıt yok: {path.name}")
        resp = self.inner.complete(**request)
        replace_bytes_atomic(path, json_bytes({
            "request": request, "text": resp.text, "usage": resp.usage.model_dump(mode="json"),
            "model": resp.model, "stop_reason": resp.stop_reason}))
        return resp
