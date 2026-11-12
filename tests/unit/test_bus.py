import pytest

from adapt_vision.agents.bus import AgentRegistry, MessageBus, envelope
from adapt_vision.agents.routing import TagGraph
from adapt_vision.domain.agents import AgentCard
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.storage.events import EventLog
from tests.fixtures.experiments import ROOT

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")


def card(role, caps=("orchestrate.route",)):
    return AgentCard(id=f"{role}.v1", role=role, version="1", tier="none", capabilities=caps,
                     input_schema="x", output_schema="y")


@pytest.fixture
def registry():
    reg = AgentRegistry()
    for c in (card("supervisor"), card("data_reliability", ("quality.drift",)),
              card("runner", ("run.experiment",)), card("planner", ("plan.experiment",))):
        reg.register(c)
    return reg


def test_bus_delivers_permitted_messages_and_logs(registry, tmp_path):
    """ADR-011 §2/§9: izinli kenarda doğrudan mesaj; her mesaj olay günlüğünde."""
    log = EventLog(tmp_path / "a2a.jsonl")
    bus = MessageBus(registry, GRAPH, log=log)
    bus.send(envelope(registry.get("supervisor.v1"), "data_reliability.v1", kind="request",
                      case_id="c1", trace_id="t1"))
    assert bus.pending("data_reliability.v1") == 1
    msgs = bus.receive("data_reliability.v1")
    assert len(msgs) == 1 and msgs[0].role == "supervisor" and bus.pending(
        "data_reliability.v1") == 0
    events = log.read_all()
    assert [e.event_type for e in events] == ["a2a.message"]
    assert events[0].attributes["recipient"] == "data_reliability.v1"


def _denied(fn):
    with pytest.raises(AdaptError) as err:
        fn()
    assert err.value.code is ErrorCode.PERMISSION_DENIED


def test_bus_rejects_unknown_spoofed_unpermitted_and_unverified(registry):
    """ADR-011 §7 zero trust: kimlik, rol, kenar ve imza her mesajda denetlenir."""
    bus = MessageBus(registry, GRAPH)
    sup = registry.get("supervisor.v1")
    _denied(lambda: bus.send(envelope(sup, "yok.v1", kind="request", case_id="c1",
                                      trace_id="t1")))
    spoof = envelope(registry.get("runner.v1"), "planner.v1", kind="request", case_id="c1",
                     trace_id="t1").model_copy(update={"role": "supervisor"})
    _denied(lambda: bus.send(spoof))
    _denied(lambda: bus.send(envelope(registry.get("runner.v1"), "planner.v1", kind="request",
                                      case_id="c1", trace_id="t1")))
    strict = MessageBus(registry, GRAPH, verifier=lambda env: env.signature == "ok")
    _denied(lambda: strict.send(envelope(sup, "planner.v1", kind="request", case_id="c1",
                                         trace_id="t1")))
    strict.send(envelope(sup, "planner.v1", kind="request", case_id="c1", trace_id="t1",
                         signature="ok"))


def test_registry_rejects_duplicates_and_out_of_vocabulary_capabilities():
    reg = AgentRegistry()
    reg.register(card("supervisor"))
    with pytest.raises(ValueError):
        reg.register(card("supervisor"))
    with pytest.raises(ValueError):
        reg.register(card("judge", ("validate.magic",)))
