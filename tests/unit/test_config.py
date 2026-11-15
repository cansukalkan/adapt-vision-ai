from pathlib import Path

from adapt_vision.config import Settings


def test_defaults_point_to_local_postgres_and_project_data(monkeypatch, tmp_path):
    for key in ("ADAPT_DATABASE_URL", "ADAPT_DATA_ROOT", "ADAPT_PROJECT_ROOT"):
        monkeypatch.delenv(key, raising=False)
    settings = Settings(_env_file=None, project_root=tmp_path)
    assert settings.database_url.startswith("postgresql+psycopg://")
    assert "127.0.0.1:5433" in settings.database_url
    assert settings.data_root == tmp_path / "data"
    assert settings.api_host == "127.0.0.1"


def test_environment_variable_overrides_database_url(monkeypatch, tmp_path):
    monkeypatch.setenv("ADAPT_DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:1/x")
    settings = Settings(_env_file=None, project_root=tmp_path)
    assert settings.database_url == "postgresql+psycopg://u:p@127.0.0.1:1/x"


def test_relative_data_root_is_resolved_against_project_root(monkeypatch, tmp_path):
    monkeypatch.setenv("ADAPT_DATA_ROOT", "veri")
    settings = Settings(_env_file=None, project_root=tmp_path)
    assert settings.data_root == tmp_path / "veri"


def test_absolute_data_root_is_kept(monkeypatch, tmp_path):
    absolute = tmp_path / "mutlak"
    monkeypatch.setenv("ADAPT_DATA_ROOT", str(absolute))
    settings = Settings(_env_file=None, project_root=Path("/baska"))
    assert settings.data_root == absolute
