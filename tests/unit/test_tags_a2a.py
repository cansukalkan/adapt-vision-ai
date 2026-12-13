"""Görev dağıtım grafı (TAG) ve A2A görev yaşam döngüsü (DEC-011 §2, §8)."""

import copy
from datetime import UTC, datetime
from types import SimpleNamespace

from adapt_vision.agents import pipeline, router
from adapt_vision.domain import a2a, tags
from adapt_vision.domain.messages import load_permissions
from adapt_vision.office.layout import load_layout


def test_graph_is_valid_and_covers_every_role():
    roles = {a.role_id for a in load_layout().agents}
    assert tags.validate(known_roles=roles) == []
    assert set(load_permissions()) == roles


def test_pipeline_roles_come_from_graph():
    allocation = tags.allocation("case")
    for step, role in pipeline.BEFORE_GATES + pipeline.AFTER:
        assert allocation[step] == role
    assert router.SECOND_OPINION_STEPS == [("second_opinion", "failure_analyst")]
    assert allocation["judge"] == "acceptance_judge"


def test_ambiguous_or_missing_tag_is_rejected():
    data = copy.deepcopy(tags.load())
    data["roles"]["reporter"].append("vision.match")  # iki rol aynı etiketi taşıyor
    assert any("vision.match" in p and "2 rol" in p for p in tags.validate(data))
    data = copy.deepcopy(tags.load())
    data["roles"]["patch_matcher"] = []
    assert any("etiketi boş" in p for p in tags.validate(data))


def _event(seq, kind, role=None, target=None, task=None):
    return SimpleNamespace(seq=seq, event_type=kind, role_id=role, target_role_id=target,
                           task_id=task, trace_id="case_1",
                           occurred_at=datetime(2026, 11, 17, tzinfo=UTC))


def test_tasks_follow_lifecycle_from_real_event_order():
    events = [_event(1, "tool_started", "queue_manager", task="j:claim"),
              _event(2, "tool_completed", "queue_manager", task="j:claim"),
              _event(3, "handoff", "queue_manager", "supervisor"),
              _event(4, "task_assigned", "supervisor"),
              _event(5, "tool_started", "supervisor", task="j:intake"),
              _event(6, "tool_progress", "supervisor", task="j:intake"),
              _event(7, "tool_completed", "supervisor", task="j:intake")]
    found, violations = a2a.tasks_from_events(events)
    assert violations == []
    intake = next(t for t in found if t.step == "intake")
    assert intake.from_role == "queue_manager" and intake.to_role == "supervisor"
    assert [h.state for h in intake.history] == ["submitted", "working", "completed"]


def test_out_of_order_events_are_reported():
    events = [_event(1, "tool_completed", "router", task="j:route")]
    _, violations = a2a.tasks_from_events(events)
    assert violations and "başlangıç → completed" in violations[0]


def test_agent_cards_carry_tags_actions_and_key():
    layout = load_layout()
    cards = a2a.cards(layout, tags.load(), load_permissions(),
                      {"patch_matcher": {"key_id": "ed25519:abc"}})
    matcher = next(c for c in cards if c.role_id == "patch_matcher")
    assert matcher.capabilities == ["vision.match"] and "score_patches" in matcher.allowed_actions
    assert matcher.key_id == "ed25519:abc" and len(cards) == 28
