from pathlib import Path

import pytest

from tests.unit.test_trace_view import make_case, make_policy_run

APP = Path(__file__).resolve().parents[2] / "src" / "adapt_vision" / "interfaces" / \
    "streamlit_app.py"


def test_streamlit_app_renders_trace_and_console(tmp_path, monkeypatch):
    """needs §18: Ajan Karar İzi + Deney Konsolu ekranları hatasız çizilir."""
    testing = pytest.importorskip("streamlit.testing.v1")
    make_case(tmp_path / "cases" / "c1")
    make_policy_run(tmp_path / "policies" / "e0")
    monkeypatch.setenv("ADAPT_RUNS_ROOT", str(tmp_path))
    at = testing.AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert not at.exception
    assert any("capsule" in s.value for s in at.subheader)
    assert len(at.dataframe) >= 3


def test_streamlit_app_handles_empty_root(tmp_path, monkeypatch):
    testing = pytest.importorskip("streamlit.testing.v1")
    monkeypatch.setenv("ADAPT_RUNS_ROOT", str(tmp_path / "yok"))
    at = testing.AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert not at.exception and len(at.info) == 2
