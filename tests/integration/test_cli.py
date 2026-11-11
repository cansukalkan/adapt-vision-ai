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


def test_experiment_command_runs_classic_reference(contents, tmp_path):
    out = tmp_path / "exp"
    result = runner.invoke(app, [
        "experiment", "--bundle-dir", str(contents.root.parent), "--category", "bottle",
        "--family", "classic", "--out", str(out), "--no-dev-corruptions"])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["family"] == "classic" and summary["conditions"] == ["clean"]
    assert (out / "metrics.json").is_file()
    bad = runner.invoke(app, ["experiment", "--bundle-dir", str(contents.root.parent),
                              "--category", "bottle", "--family", "yok", "--out", str(out)])
    assert bad.exit_code != 0


def test_feasibility_and_freeze_catalog_commands(tmp_path):
    import pandas as pd

    from adapt_vision.execution.catalog import build_catalog_v1

    rows = [{"family": family, "action_id": "baseline", "status": "ok", "gpu_seconds": 100.0,
             "cpu_seconds": 1.0, "wall_seconds": 110.0, "storage_bytes": 10}
            for family in ("patchcore", "efficientad")]
    rows += [{"family": "any", "action_id": action.id, "status": "ok", "gpu_seconds": 10.0,
              "cpu_seconds": 1.0, "wall_seconds": 11.0, "storage_bytes": 1}
             for action in build_catalog_v1().actions]
    pilot = tmp_path / "pilot_costs.csv"
    pd.DataFrame(rows).to_csv(pilot, index=False)
    feas = runner.invoke(app, ["feasibility", "--pilot-csv", str(pilot)])
    assert feas.exit_code == 0, feas.output
    assert "patchcore" in feas.output and "efficientad" in feas.output
    out = tmp_path / "action_catalog_v1.json"
    frozen = runner.invoke(app, ["freeze-catalog", "--pilot-csv", str(pilot), "--out", str(out),
                                 "--pilot-ref", "pilot_capsule_seed0"])
    assert frozen.exit_code == 0, frozen.output
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["frozen_at"] and data["pilot_ref"] == "pilot_capsule_seed0"
    assert len(frozen.output.strip().split()[-1]) == 64  # katalog SHA-256'sı yazdırılır
