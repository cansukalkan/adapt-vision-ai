"""Ortak test düzeneği.

Veri tabanı testleri **gerçek PostgreSQL** üzerinde koşar (needs §30.2).
Önce şunu çalıştırın: ``docker compose up -d db``.
Testler yalnız ``adapt_test`` veri tabanını kullanır, asıl ``adapt`` veri tabanına dokunmaz.
"""

from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from adapt_vision.storage.db import make_engine, make_session_factory, upgrade_database
from adapt_vision.storage.models import Base

DEFAULT_TEST_URL = "postgresql+psycopg://adapt:adapt_local_dev@127.0.0.1:5433/adapt_test"


def _test_url() -> str:
    url = os.environ.get("ADAPT_TEST_DATABASE_URL", DEFAULT_TEST_URL)
    if not url.rstrip("/").endswith("_test"):
        raise RuntimeError("Güvenlik: test veri tabanı adı '_test' ile bitmeli.")
    return url


@pytest.fixture(scope="session")
def database_url() -> str:
    url = _test_url()
    engine = make_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
    except OperationalError as exc:  # pragma: no cover - ortam hatası
        pytest.exit(
            "Test veri tabanına bağlanılamadı. Önce 'docker compose up -d db' çalıştırın.\n"
            f"Ayrıntı: {exc.orig}",
            returncode=2,
        )
    finally:
        engine.dispose()
    upgrade_database(url)
    return url


@pytest.fixture(scope="session")
def engine(database_url):
    engine = make_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine):
    yield make_session_factory(engine)
    tables = ", ".join(t.name for t in reversed(Base.metadata.sorted_tables))
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
