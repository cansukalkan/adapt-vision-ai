from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.storage.events import EventLog, make_event

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_append_and_read_roundtrip(tmp_path):
    log = EventLog(tmp_path / "events.jsonl")
    e1 = make_event("data.ingested", "trace_1", "asset_1", attributes={"n": 3}, now=NOW)
    e2 = make_event("data.quarantined", "trace_1", "asset_2", payload_ref="q/1.json", now=NOW)
    log.append(e1)
    log.append(e2)
    assert log.read_all() == [e1, e2]
    assert e1.event_id != e2.event_id


def test_missing_log_reads_empty(tmp_path):
    assert EventLog(tmp_path / "none.jsonl").read_all() == []


def test_torn_final_line_is_ignored_but_mid_file_corruption_fails(tmp_path):
    path = tmp_path / "events.jsonl"
    log = EventLog(path)
    e1 = make_event("a.b", "t", "x", now=NOW)
    log.append(e1)
    with path.open("a", encoding="utf-8") as fh:
        fh.write('{"event_id": "evt_torn"')  # çökme sırasında yarım kalan yazım
    assert log.read_all() == [e1]
    path.write_text('{"broken": true}\n' + path.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(ValidationError):
        log.read_all()


def test_event_type_must_be_dotted_lowercase():
    with pytest.raises(ValidationError):
        make_event("Data Ingested", "t", "x", now=NOW)
