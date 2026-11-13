import asyncio

import pytest

from adapt_vision.agents.research_tools import PERMISSIONS, ResearchContext, build_research_tools
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.agents import ToolCall
from adapt_vision.execution.catalog import initial_config
from adapt_vision.execution.evaluator import CachedEvaluator
from tests.fixtures.experiments import CATALOG

mcp = pytest.importorskip("mcp")


def test_mcp_exposes_read_only_tools_through_the_same_gateway(contents, tmp_path):
    """ADR-011 §1: tek iş mantığı; MCP aynı ToolGateway'den geçer; yazma/terfi araçları yok."""
    from adapt_vision.interfaces.mcp_server import build_mcp_server

    cfg = initial_config("classic")
    CachedEvaluator(contents, category="bottle", seed=0, cache_root=tmp_path,
                    conditions=dev_conditions()[:1], n_bootstrap=50)(cfg)
    gw = ToolGateway(build_research_tools(ResearchContext(contents, tmp_path, CATALOG)),
                     PERMISSIONS)
    args = {"category": "bottle", "seed": 0, "config_key": cfg.key()}

    async def main():
        async with mcp.Client(build_mcp_server(gw)) as client:
            names = {t.name for t in (await client.list_tools()).tools}
            good = await client.call_tool("experiment_summary", {"arguments": args})
            bad = await client.call_tool("experiment_summary",
                                         {"arguments": {**args, "config_key": "x"}})
            return names, good, bad

    names, good, bad = asyncio.run(main())
    assert names == {"quality_signal", "experiment_summary", "action_catalog",
                     "evidence_search", "evidence_verify"}
    direct = gw.call(ToolCall(call_id="d", tool="experiment_summary", arguments=args,
                              caller="supervisor.v1"), caller_role="supervisor", trace_id="t")
    assert not good.is_error and good.structured_content["data"] == direct.data
    assert bad.structured_content["ok"] is False
    assert bad.structured_content["error"]["code"] == "INVALID_SCHEMA"
