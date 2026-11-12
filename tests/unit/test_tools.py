import pytest
from pydantic import BaseModel, ConfigDict

from adapt_vision.agents.tools import ToolGateway, ToolRegistry, ToolSpec
from adapt_vision.domain.agents import ToolCall
from adapt_vision.storage.events import EventLog


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")
    x: int


class Out(BaseModel):
    y: int


def _missing(args):
    raise FileNotFoundError("metrics.json")


def _registry():
    reg = ToolRegistry()
    reg.register(ToolSpec("double", "iki kat", Args, lambda a: Out(y=2 * a.x)))
    reg.register(ToolSpec("missing", "eksik kanıt", Args, _missing))
    return reg


def _call(gw, tool, arguments, role="planner"):
    return gw.call(ToolCall(call_id=f"c_{tool}", tool=tool, arguments=arguments,
                            caller=f"{role}.v1"), caller_role=role, trace_id="t1")


def test_gateway_enforces_permissions_schema_and_structured_errors(tmp_path):
    """needs §17 / ADR-011 §7: izin, şema ve yapılandırılmış hata her çağrıda; olay kaydı."""
    log = EventLog(tmp_path / "tools.jsonl")
    gw = ToolGateway(_registry(), {"planner": frozenset({"double", "missing"})}, log=log)
    ok = _call(gw, "double", {"x": 2})
    assert ok.ok and ok.data == {"y": 4} and ok.duration_seconds >= 0
    cases = [("double", {"x": 2}, "judge", "PERMISSION_DENIED"),
             ("yok", {"x": 2}, "planner", "PERMISSION_DENIED"),
             ("double", {"x": "a"}, "planner", "INVALID_SCHEMA"),
             ("double", {"x": 1, "z": 0}, "planner", "INVALID_SCHEMA"),
             ("missing", {"x": 1}, "planner", "INSUFFICIENT_EVIDENCE")]
    for tool, args, role, code in cases:
        res = _call(gw, tool, args, role)
        assert not res.ok and res.error["code"] == code, (tool, role)
    events = log.read_all()
    assert len(events) == 6 and {e.event_type for e in events} == {"tool.call"}


def test_registry_rejects_duplicate_tools():
    reg = _registry()
    with pytest.raises(ValueError):
        reg.register(ToolSpec("double", "x", Args, lambda a: Out(y=0)))
