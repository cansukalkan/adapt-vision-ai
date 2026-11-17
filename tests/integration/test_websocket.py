"""WebSocket olay kanalı (DEC-011 §9): sıra, yeniden bağlanınca kaldığı yerden devam."""

import pytest
from fastapi.testclient import TestClient

from adapt_vision.config import Settings
from adapt_vision.interfaces.api import create_app
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.events import append_event


@pytest.fixture
def client(database_url):
    with TestClient(create_app(Settings(_env_file=None, database_url=database_url))) as c:
        yield c


def _add(session_factory, n, trace="ws_test"):
    with session_scope(session_factory) as session:
        for i in range(n):
            append_event(session, event_type="tool_started", trace_id=trace,
                         summary=f"olay {i}", role_id="router", status="running")


def _receive_office(ws, count):
    got = []
    while len(got) < count:
        message = ws.receive_json()
        if message["type"] == "office":
            got.append(message)
    return got


def test_websocket_streams_events_in_order_and_resumes(client, session_factory):
    with session_scope(session_factory) as session:
        start = repo.last_event_seq(session)
    _add(session_factory, 3)
    with client.websocket_connect(f"/api/office/ws?after_seq={start}") as ws:
        hello = ws.receive_json()
        assert hello == {"type": "hello", "after_seq": start, "transport": "websocket"}
        first = _receive_office(ws, 3)
    seqs = [m["seq"] for m in first]
    assert seqs == sorted(seqs) and all(s > start for s in seqs)
    assert [m["event"]["summary"] for m in first] == ["olay 0", "olay 1", "olay 2"]

    _add(session_factory, 2)  # bağlantı kapalıyken gelen olaylar
    with client.websocket_connect(f"/api/office/ws?after_seq={seqs[-1]}") as ws:
        ws.receive_json()  # hello
        resumed = _receive_office(ws, 2)
    assert [m["event"]["summary"] for m in resumed] == ["olay 0", "olay 1"]
    assert resumed[0]["seq"] > seqs[-1]  # tekrar yok, kayıp yok
