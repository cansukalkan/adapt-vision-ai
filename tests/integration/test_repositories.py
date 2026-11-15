import pytest
from sqlalchemy import func, select

from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import Case, Event

SOURCE = {
    "id": "mvtec_ad",
    "name": "MVTec AD",
    "uri": "https://www.mvtec.com/research-teaching/datasets/mvtec-ad",
    "license_id": "CC-BY-NC-SA-4.0",
    "access_scope": "development",
    "source_version": "archive-sha256:cf43",
    "attribution": "Bergmann vd., CVPR 2019",
}
INDEX = {
    "root": "demo/fixtures/mvtec_ad",
    "fixtures": [
        {"fixture_id": "nut_train_good_000", "category": "nut", "official_split": "train",
         "defect_type": "good", "is_anomaly": False, "path": "nut/a.png", "mask_path": None,
         "sha256": "a" * 64, "width": 10, "height": 8, "source_path": "nut/train/good/000.png"},
        {"fixture_id": "nut_test_crack_001", "category": "nut", "official_split": "test",
         "defect_type": "crack", "is_anomaly": True, "path": "nut/b.png",
         "mask_path": "nut/b_mask.png", "sha256": "b" * 64, "width": 10, "height": 8,
         "source_path": "nut/test/crack/001.png"},
    ],
}


@pytest.fixture
def seeded(session_factory):
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, INDEX, SOURCE)
    return session_factory


def test_seed_is_idempotent(session_factory):
    with session_scope(session_factory) as session:
        first = repo.seed_fixtures(session, INDEX, SOURCE)
    with session_scope(session_factory) as session:
        second = repo.seed_fixtures(session, INDEX, SOURCE)
        assets = repo.list_assets(session)
    assert (first.inserted, first.skipped) == (2, 0)
    assert (second.inserted, second.skipped) == (0, 2)
    assert len(assets) == 2
    assert assets[0].id == "ast_" + "a" * 16
    assert assets[1].raw_uri == "demo/fixtures/mvtec_ad/nut/b.png"
    assert assets[1].mask_uri == "demo/fixtures/mvtec_ad/nut/b_mask.png"


def test_create_case_writes_case_and_event_together(seeded):
    with session_scope(seeded) as session:
        case, created = repo.create_case(session, "ast_" + "b" * 16, "Çatlak şüphesi", None, None)
    assert created and case.status == "queued" and case.id.startswith("case_")
    with session_scope(seeded) as session:
        events = repo.list_events_after(session, 0, 10)
    assert [e.event_type for e in events] == ["case_created", "job_queued"]
    assert events[0].trace_id == case.id
    assert events[0].artifact_refs == ["ast_" + "b" * 16]
    assert events[0].mode == "live"


def test_failed_event_write_rolls_back_case(seeded, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("olay yazılamadı")

    monkeypatch.setattr(repo, "append_event", boom)
    with pytest.raises(RuntimeError), session_scope(seeded) as session:
        repo.create_case(session, "ast_" + "a" * 16, "x", None, None)
    with session_scope(seeded) as session:
        assert session.scalar(select(func.count()).select_from(Case)) == 0
        assert session.scalar(select(func.count()).select_from(Event)) == 0


def test_same_idempotency_key_and_payload_returns_existing_case(seeded):
    with session_scope(seeded) as session:
        first, created_1 = repo.create_case(session, "ast_" + "a" * 16, "t", "n", "key-1")
    with session_scope(seeded) as session:
        again, created_2 = repo.create_case(session, "ast_" + "a" * 16, "t", "n", "key-1")
        assert session.scalar(select(func.count()).select_from(Event)) == 2  # vaka + kuyruk
    assert created_1 and not created_2 and again.id == first.id


def test_same_idempotency_key_with_different_payload_conflicts(seeded):
    with session_scope(seeded) as session:
        repo.create_case(session, "ast_" + "a" * 16, "t", None, "key-1")
    with pytest.raises(AppError) as info, session_scope(seeded) as session:
        repo.create_case(session, "ast_" + "a" * 16, "başka başlık", None, "key-1")
    assert info.value.code is ErrorCode.IDEMPOTENCY_CONFLICT
    assert info.value.http_status == 409


def test_cases_without_key_are_independent(seeded):
    with session_scope(seeded) as session:
        a, _ = repo.create_case(session, "ast_" + "a" * 16, "t", None, None)
        b, _ = repo.create_case(session, "ast_" + "a" * 16, "t", None, None)
        assert [c.id for c in repo.list_cases(session)] == [b.id, a.id]  # en yeni önce
    assert a.id != b.id


def test_unknown_asset_or_case_is_not_found(seeded):
    with pytest.raises(AppError) as info, session_scope(seeded) as session:
        repo.create_case(session, "ast_yok", "t", None, None)
    assert info.value.code is ErrorCode.NOT_FOUND
    with pytest.raises(AppError), session_scope(seeded) as session:
        repo.get_case(session, "case_yok")


def test_events_after_cursor_respects_order_and_limit(seeded):
    with session_scope(seeded) as session:
        for i in range(5):
            repo.append_event(session, event_type="note", trace_id="t", summary=f"olay {i}")
    with session_scope(seeded) as session:
        page = repo.list_events_after(session, 2, 2)
        rest = repo.list_events_after(session, page[-1].seq, 100)
    assert [e.seq for e in page] == [3, 4]
    assert [e.summary for e in rest] == ["olay 4"]


def test_dark_copy_keeps_the_split_group_and_source_of_its_parent(session_factory):
    import json

    from adapt_vision.config import PROJECT_ROOT
    from adapt_vision.data.commands import MVTEC_SOURCE

    fixtures = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(
        encoding="utf-8"))
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, fixtures, MVTEC_SOURCE)
        parent = repo.list_assets(session)[0]
        copy = repo.register_dark_copy(session, PROJECT_ROOT, parent.id)
        again = repo.register_dark_copy(session, PROJECT_ROOT, parent.id)
        assert copy.id == again.id != parent.id
        assert (copy.group_id, copy.source_path) == (parent.group_id, parent.source_path)
        assert copy.raw_uri.startswith("demo/derived/")
