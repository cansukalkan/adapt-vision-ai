from datetime import UTC, datetime

import pytest

from adapt_vision.agents.state import CaseState, TaskBoard
from adapt_vision.domain.agents import A2AEnvelope
from adapt_vision.domain.errors import AdaptError, ErrorCode

AT = datetime(2026, 11, 12, tzinfo=UTC)


def proposal(role, version, patch, sender=None):
    return A2AEnvelope(message_id=f"m{version}", trace_id="t1", case_id="c1",
                       sender=sender or f"{role}.v1", recipient="supervisor.v1", role=role,
                       kind="proposal", state_version=version, payload={"patch": patch},
                       sent_at=AT)


def test_case_state_applies_versioned_proposals_with_role_permissions():
    """ADR-011 §2: ajan durumu doğrudan değiştirmez, öneri gönderir; sürüm eşleşmezse bayat."""
    st = CaseState("c1")
    env = proposal("data_reliability", 0, {"quality_findings": {"status": "drift"}})
    assert st.apply(env) == 1 and st.get("quality_findings") == {"status": "drift"}
    with pytest.raises(AdaptError) as err:
        st.apply(env)
    assert err.value.code is ErrorCode.STALE_STATE
    with pytest.raises(AdaptError) as err:
        st.apply(proposal("data_reliability", 1, {"verdicts": []}))
    assert err.value.code is ErrorCode.PERMISSION_DENIED
    snap = st.snapshot()
    snap["quality_findings"]["status"] = "x"
    assert st.get("quality_findings")["status"] == "drift" and st.version == 1


def test_task_board_lifecycle_and_handoff():
    """ADR-011 §2: görev aktarımı alt görevdir; üst görev girdi bekler."""
    board = TaskBoard(clock=lambda: AT)
    t = board.create(case_id="c1", sender="supervisor.v1", recipient="failure_analysis.v1",
                     capability="failure.fp_fn")
    assert t.state == "submitted" and t.task_id == "task_c1_1"
    assert board.transition(t.task_id, "working").state_version == 1
    child = board.handoff(t.task_id, to="planner.v1", capability="plan.experiment")
    assert child.parent_task_id == t.task_id and board.get(t.task_id).state == "input_required"
    board.transition(child.task_id, "working")
    done = board.transition(child.task_id, "completed", result_ref="r1")
    assert done.result_ref == "r1" and board.children(t.task_id) == [done]
    with pytest.raises(ValueError):
        board.transition(child.task_id, "working")
    with pytest.raises(ValueError):
        board.handoff(child.task_id, to="x.v1", capability="plan.experiment")
