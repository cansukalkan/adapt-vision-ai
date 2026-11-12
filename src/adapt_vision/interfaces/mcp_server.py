"""MCP sunucusu: salt okur araştırma araçları (ADR-011 §1; needs §17, §20).

Araçlar `ToolGateway` üzerinden çağrılır; izin, şema ve hata dönüşümü ajanlarla aynıdır (tek
iş mantığı). Yalnız `read_only` araçlar sunulur. Terfi, rollback ve final değerlendirme
araçları kayıtta hiç yoktur. Her araç tek bir `arguments` nesnesi alır; girdi şeması
açıklamada verilir. Sonuç `ToolResult` biçiminde yapılandırılmış içeriktir. Hata da yapılandırılmış
döner; istisna istemciye sızmaz. Çalıştırma: `adapt mcp-serve` (stdio).
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver import MCPServer

from adapt_vision.agents.tools import ToolGateway, ToolSpec
from adapt_vision.domain.agents import ToolCall


def _handler(gateway: ToolGateway, spec: ToolSpec, caller_role: str,
             trace_id: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def run(arguments: dict[str, Any]) -> dict[str, Any]:
        call = ToolCall(call_id=f"mcp_{uuid.uuid4().hex}", tool=spec.name, arguments=arguments,
                        caller=caller_role)
        return gateway.call(call, caller_role=caller_role, trace_id=trace_id).model_dump(
            mode="json")

    run.__doc__ = spec.description
    return run


def build_mcp_server(gateway: ToolGateway, *, caller_role: str = "mcp_client",
                     trace_id: str = "mcp") -> MCPServer:
    server = MCPServer("adapt-vision", instructions=(
        "ADAPT-Vision AI araştırma araçları: yalnız dev_search ve deney önbelleği okunur. "
        "Final test, terfi ve rollback bu sunucuda yoktur."))
    for spec in gateway.registry.specs():
        if not spec.read_only:
            continue
        schema = json.dumps(spec.input_model.model_json_schema(), ensure_ascii=False)
        server.add_tool(_handler(gateway, spec, caller_role, trace_id), name=spec.name,
                        description=f"{spec.description}\n\n`arguments` şeması: {schema}",
                        structured_output=True)
    return server
