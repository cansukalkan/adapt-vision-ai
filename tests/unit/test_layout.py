from types import SimpleNamespace

from adapt_vision.office.layout import derive_agent_states, load_layout


def _event(seq, role_id, status, summary="iş", mode="live"):
    return SimpleNamespace(seq=seq, role_id=role_id, status=status, summary=summary, mode=mode,
                           event_type="tool_started", occurred_at=None, trace_id="case_x")


def test_layout_has_five_departments_with_at_least_five_agents_each():
    layout = load_layout()
    assert [d.department_id for d in layout.departments] == [
        "coordination", "data", "vision", "research", "evidence"]
    assert len(layout.agents) == 28  # DEC-006, DEC-019 §4 (30 → 28)
    for department in layout.departments:
        assert sum(a.department_id == department.department_id for a in layout.agents) >= 5
    assert {a.role_id for a in layout.stations} == {"experiment_runner", "human_review"}
    departments = {d.department_id for d in layout.departments}
    assert all(a.department_id in departments for a in layout.agents)
    ids = [a.role_id for a in layout.agents] + [s.role_id for s in layout.stations]
    assert len(ids) == len(set(ids))


def test_agents_that_have_no_job_yet_say_when_they_will():
    layout = load_layout()
    by_id = {a.role_id: a for a in layout.agents}
    assert by_id["supervisor"].active_from_sprint == 2
    assert by_id["dbade_decision"].active_from_sprint == 5


def test_agents_are_idle_without_events():
    states = derive_agent_states(load_layout(), [])
    assert {s.status for s in states} == {"idle"}


def test_latest_live_event_sets_state_and_synthetic_events_are_ignored():
    events = [_event(3, "vision_analyst", "running", "çalışıyor"),
              _event(5, "vision_analyst", "completed", "bitti"),
              _event(9, "validator", "running", "sahte", mode="synthetic")]
    states = {s.role_id: s for s in derive_agent_states(load_layout(), events)}
    assert states["vision_analyst"].status == "completed"
    assert states["vision_analyst"].current_task == "bitti"
    assert states["validator"].status == "idle"
    assert states["human_review"].status == "idle"


def test_a_department_with_fewer_than_five_agents_is_rejected():
    import pytest

    from adapt_vision.office.layout import Layout

    data = load_layout().model_dump()
    data["agents"] = [a for a in data["agents"] if a["role_id"] != "reporter"]
    with pytest.raises(ValueError, match="en az 5"):
        Layout.model_validate(data)


def test_desks_do_not_overlap():
    agents = load_layout().agents
    for i, a in enumerate(agents):
        for b in agents[i + 1:]:
            assert abs(a.desk.x - b.desk.x) >= 2.8 or abs(a.desk.z - b.desk.z) >= 3.0, (a, b)
