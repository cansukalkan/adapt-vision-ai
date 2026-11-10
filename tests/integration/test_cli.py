import json

from typer.testing import CliRunner

from adapt_vision.interfaces.cli import app

runner = CliRunner()


def test_scan_mvtec_writes_report(mvtec_root, tmp_path):
    out = tmp_path / "reports" / "coverage.md"
    result = runner.invoke(app, ["scan-mvtec", str(mvtec_root), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "| bottle |" in out.read_text(encoding="utf-8")


def test_scan_mvtec_reports_missing_root(tmp_path):
    result = runner.invoke(app, ["scan-mvtec", str(tmp_path / "missing")])
    assert result.exit_code != 0


def test_env_command_writes_json(tmp_path):
    out = tmp_path / "env.json"
    result = runner.invoke(app, ["env", "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "packages" in json.loads(out.read_text(encoding="utf-8"))
