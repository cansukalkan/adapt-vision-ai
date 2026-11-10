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


def test_prepare_and_bundle_commands(mvtec_settings, monkeypatch):
    monkeypatch.setenv("ADAPT_DATA_ROOT", str(mvtec_settings.data_root))
    monkeypatch.setenv("ADAPT_FINAL_ROOT", str(mvtec_settings.final_root))
    common = ["--categories", "bottle,metal_nut", "--archive-sha256", "c" * 64,
              "--acquired-at", "2026-11-10T15:38:00+03:00"]
    stats = runner.invoke(app, ["dedup-stats", *common])
    assert stats.exit_code == 0, stats.output
    assert "bottle" in stats.output
    result = runner.invoke(app, ["prepare", *common, "--seed", "42",
                                 "--max-distance", "bottle=4,metal_nut=4",
                                 "--split-id", "split_cli"])
    assert result.exit_code == 0, result.output
    assert "Veri hazırlık raporu" in result.output
    bundle = runner.invoke(app, ["bundle", "--split-id", "split_cli"])
    assert bundle.exit_code == 0, bundle.output
    assert bundle.output.strip().endswith("research_split_cli.zip")


def test_parse_thresholds():
    from adapt_vision.interfaces.cli import parse_thresholds

    assert parse_thresholds("4") == 4
    assert parse_thresholds("tile=25, capsule=4") == {"tile": 25, "capsule": 4}
