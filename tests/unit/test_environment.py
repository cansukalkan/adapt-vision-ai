import json

from adapt_vision.execution.environment import capture_environment


def test_environment_has_reproducibility_fields(tmp_path):
    info = capture_environment(repo_dir=tmp_path)  # git deposu olmayan dizin
    assert {"schema_version", "captured_at", "python", "platform", "cpu_count",
            "packages", "git", "torch"} <= info.keys()
    assert info["git"] == {"commit": None, "dirty": None}
    assert "pydantic" in info["packages"] and info["packages"]["pydantic"]
    json.dumps(info)  # JSON'a yazılabilir olmalı


def test_environment_never_captures_env_var_values(monkeypatch, tmp_path):
    """NFR-09: gizli anahtarlar kayda girmez."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-very-secret-value")
    assert "sk-test-very-secret-value" not in json.dumps(capture_environment(repo_dir=tmp_path))
