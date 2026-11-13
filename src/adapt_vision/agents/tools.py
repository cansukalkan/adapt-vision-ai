"""Araç kaydı ve geçidi (needs §17, §20; ADR-011 §1, §7).

Araçlar tek yerde tanımlanır; ajanlar ve MCP sunucusu aynı `ToolGateway`'den geçer (tek iş
mantığı, needs §17). Geçit her çağrıda şunları yapar:
- çağıranın rolünü izin tablosuna karşı denetler (zero trust);
- girdiyi şemayla doğrular;
- süreyi ölçer;
- hatayı yapılandırılmış `ToolResult`'a çevirir.

Eksik dosya ya da anahtar `INSUFFICIENT_EVIDENCE` olur. Beklenmeyen istisna bir hatadır ve
yükseltilir. Her çağrı olay günlüğüne yazılır.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from adapt_vision.domain.agents import ToolCall, ToolResult
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.storage.events import EventLog, make_event


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_model: type[BaseModel]
    handler: Callable[[Any], BaseModel]
    read_only: bool = True


class ToolRegistry:
    def __init__(self) -> None:
        self._specs: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._specs:
            raise ValueError(f"araç zaten kayıtlı: {spec.name}")
        self._specs[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._specs.get(name)

    def specs(self) -> list[ToolSpec]:
        return list(self._specs.values())


class ToolGateway:
    def __init__(self, registry: ToolRegistry, permissions: Mapping[str, frozenset[str]], *,
                 log: EventLog | None = None, token_verifier: Any = None) -> None:
        self.registry, self.permissions, self.log = registry, permissions, log
        self.token_verifier = token_verifier  # PB-49: her çağrıda yetki tokenı doğrulanır

    def _run(self, call: ToolCall, caller_role: str) -> BaseModel:
        spec = self.registry.get(call.tool)
        if spec is None:
            raise AdaptError(ErrorCode.PERMISSION_DENIED, f"bilinmeyen araç: {call.tool}")
        if call.tool not in self.permissions.get(caller_role, frozenset()):
            raise AdaptError(ErrorCode.PERMISSION_DENIED,
                             f"{caller_role} bu aracı çağıramaz: {call.tool}")
        if self.token_verifier is not None:
            self.token_verifier.check(call.capability_token, tool=call.tool, subject=call.caller)
        try:
            args = spec.input_model.model_validate(call.arguments)
        except ValidationError as exc:
            raise AdaptError(ErrorCode.INVALID_SCHEMA,
                             str(exc).splitlines()[0][:300]) from exc
        try:
            return spec.handler(args)
        except (FileNotFoundError, KeyError) as exc:
            raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, type(exc).__name__) from exc

    def call(self, call: ToolCall, *, caller_role: str, trace_id: str) -> ToolResult:
        start = time.perf_counter()
        try:
            out = self._run(call, caller_role)
            result = ToolResult(call_id=call.call_id, tool=call.tool, ok=True,
                                data=out.model_dump(mode="json"),
                                duration_seconds=time.perf_counter() - start)
        except AdaptError as exc:
            result = ToolResult(call_id=call.call_id, tool=call.tool, ok=False,
                                error=exc.to_dict(), duration_seconds=time.perf_counter() - start)
        if self.log is not None:
            self.log.append(make_event("tool.call", trace_id, call.call_id, attributes={
                "tool": call.tool, "caller": call.caller, "caller_role": caller_role,
                "ok": result.ok, "code": (result.error or {}).get("code"),
                "duration_seconds": result.duration_seconds}))
        return result
