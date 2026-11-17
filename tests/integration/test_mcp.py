"""MCP sunucusu (DEC-011 §1): araçlar gerçek API üzerinden, yazma aracı onay ister."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from adapt_vision.config import PROJECT_ROOT, Settings
from adapt_vision.data.commands import MVTEC_SOURCE
from adapt_vision.interfaces.api import create_app
from adapt_vision.interfaces.mcp_server import build_server
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope

FIXTURES = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(encoding="utf-8"))


@pytest.fixture
def server(database_url, session_factory):
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)
    with TestClient(create_app(Settings(_env_file=None, database_url=database_url))) as http:
        yield build_server(http)


def call(server, name, args=None):
    result = asyncio.run(server.call_tool(name, args or {}))
    assert not result.is_error, result
    return json.loads(result.content[0].text)


def test_tools_are_listed():
    names = {t.name for t in asyncio.run(build_server(None).list_tools())}
    assert {"list_assets", "create_case", "case_status", "search_evidence", "model_quality",
            "project_summary", "agent_cards", "case_tasks"} <= names


def test_read_tools_go_through_api(server):
    assets = call(server, "list_assets", {"defect_only": True})
    assert assets["count"] == 3 and all(a["is_anomaly"] for a in assets["assets"])
    cards = call(server, "agent_cards")
    assert len(cards["agents"]) == 30
    hits = call(server, "search_evidence", {"query": "memory bank nominal patch features"})
    assert hits["results"] and hits["index_version"].startswith("hybrid")


def test_create_case_requires_confirmation_and_then_queues(server):
    asset = call(server, "list_assets")["assets"][0]["id"]
    refused = call(server, "create_case", {"asset_id": asset})
    assert refused["created"] is False
    created = call(server, "create_case", {"asset_id": asset, "confirm": True,
                                           "title": "MCP vakası"})
    assert created["created"] is True and created["status"] == "queued"
    status = call(server, "case_status", {"case_id": created["case_id"]})
    assert status["status"] == "queued" and status["score"] is None


def test_api_errors_surface_as_tool_errors(server):
    from mcp.server.mcpserver.exceptions import ToolError

    with pytest.raises(ToolError, match="case_status"):  # protokolde is_error yanıtı olur
        asyncio.run(server.call_tool("case_status", {"case_id": "case_yok"}))
