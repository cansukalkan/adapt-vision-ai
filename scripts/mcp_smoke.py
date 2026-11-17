"""MCP uçtan uca deneme: `adapt mcp` sürecini resmî MCP istemcisiyle (stdio) kullanır.

Çalıştırma (API ve worker açıkken):  uv run python scripts/mcp_smoke.py
Gerçek bir vaka açar, ajan zincirinin bitmesini bekler ve sonucu MCP üzerinden okur.
"""

from __future__ import annotations

import asyncio
import json
import shutil
import sys
import time
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


def data(result) -> dict:
    return json.loads(result.content[0].text)


async def main() -> None:
    adapt = shutil.which("adapt", path=str(Path(sys.executable).parent)) or "adapt"
    params = StdioServerParameters(command=adapt, args=["mcp"])
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        info = await session.initialize()
        print(f"Sunucu: {info.server_info.name} {info.server_info.version}")
        tools = await session.list_tools()
        print("Araçlar:", ", ".join(t.name for t in tools.tools))
        assets = data(await session.call_tool("list_assets", {"category": "screw"}))
        if not assets["count"]:
            assets = data(await session.call_tool("list_assets", {"category": "capsule",
                                                                  "defect_only": True}))
        asset = assets["assets"][0]
        print(f"Seçilen görüntü: {asset['category']} · {asset['defect_type']}")
        refused = data(await session.call_tool("create_case", {"asset_id": asset["id"]}))
        print("Onaysız vaka açma:", refused["created"], "·", refused["reason"][:60])
        created = data(await session.call_tool("create_case", {
            "asset_id": asset["id"], "confirm": True, "title": "MCP üzerinden açılan vaka"}))
        print("Vaka açıldı:", created["case_id"])
        status = {}
        for _ in range(120):
            status = data(await session.call_tool("case_status", {"case_id": created["case_id"]}))
            if status["status"] not in ("queued", "analyzing", "created"):
                break
            time.sleep(2)
        print(json.dumps({k: status[k] for k in ("status", "score", "decision_threshold",
                                                  "predicted_defect", "route", "judge",
                                                  "steps")}, ensure_ascii=False))
        tasks = data(await session.call_tool("case_tasks", {"case_id": created["case_id"]}))
        print(f"A2A görevleri: {len(tasks['tasks'])} · durumlar {tasks['states']} · ihlal "
              f"{len(tasks['violations'])}")


if __name__ == "__main__":
    asyncio.run(main())
