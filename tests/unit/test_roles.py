from types import SimpleNamespace

from adapt_vision.office.roles import derive_role_states, load_roles


def _event(seq, role_id, status, summary="iş"):
    return SimpleNamespace(seq=seq, role_id=role_id, status=status, summary=summary,
                           event_type="x", occurred_at=None)


def test_project_defines_four_office_roles():
    roles = load_roles()
    assert [r.role_id for r in roles] == [
        "supervisor", "data_reliability", "vision_analyst", "experiment"]
    assert all(r.display_name and r.description for r in roles)


def test_roles_are_idle_without_any_role_event():
    states = derive_role_states(load_roles(), [_event(1, None, "created")])
    assert {s.status for s in states} == {"idle"}
    assert all(s.current_task is None for s in states)


def test_latest_event_of_a_role_sets_its_state_regardless_of_input_order():
    events = [_event(5, "vision_analyst", "completed", "bitti"),
              _event(3, "vision_analyst", "running", "çalışıyor")]
    states = {s.role_id: s for s in derive_role_states(load_roles(), events)}
    assert states["vision_analyst"].status == "completed"
    assert states["vision_analyst"].current_task == "bitti"
    assert states["vision_analyst"].last_seq == 5
    assert states["supervisor"].status == "idle"
