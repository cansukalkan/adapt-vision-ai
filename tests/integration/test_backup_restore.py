"""Yedek → geçici boş veri tabanına geri yükleme (gerçek PostgreSQL, docker compose db)."""

import json
import shutil

import pytest
from sqlalchemy import text

from adapt_vision.config import PROJECT_ROOT
from adapt_vision.data.commands import MVTEC_SOURCE
from adapt_vision.domain.errors import AppError
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.backup import create_backup, verify_backup
from adapt_vision.storage.db import session_scope

pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="docker gerekli")
FIXTURES = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(encoding="utf-8"))


def _seed_case(factory):
    with session_scope(factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)
        case, _ = repo.create_case(session, repo.list_assets(session)[0].id, "Yedek testi", None,
                                   None)
        return case.id


def test_backup_restores_into_an_empty_database_with_identical_counts(
        database_url, session_factory, engine, tmp_path):
    case_id = _seed_case(session_factory)
    with engine.begin() as connection:  # tutarlı yedek: çalışan iş olmamalı
        connection.execute(text("UPDATE jobs SET status = 'completed'"))
    backup = create_backup(PROJECT_ROOT, database_url, "adapt_test", "adapt", tmp_path)
    assert (backup / "metadata.dump").stat().st_size > 0
    report = verify_backup(PROJECT_ROOT, backup, database_url, "adapt", case_id)
    assert report["ok"] is True, report["checks"]
    assert report["restored"]["tables"]["cases"] == 1
    assert report["sample_case"]["title"] == "Yedek testi"


def test_backup_is_refused_while_a_job_is_running(database_url, session_factory, tmp_path):
    from adapt_vision.storage import jobs

    _seed_case(session_factory)
    with session_scope(session_factory) as session:
        jobs.claim_next(session, "w", 60)
    with pytest.raises(AppError):
        create_backup(PROJECT_ROOT, database_url, "adapt_test", "adapt", tmp_path)
