import json

from typer.testing import CliRunner

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.execution.catalog import initial_config
from adapt_vision.execution.evaluator import CachedEvaluator
from adapt_vision.interfaces.cli import app
from tests.fixtures.experiments import ROOT


def test_agent_case_cli_runs_rule_mode_on_cached_incumbent(contents, tmp_path):
    """needs §10.1: gerçek araçlarla bir teşhis döngüsü; LLM kapalı (kural fallback)."""
    CachedEvaluator(contents, category="bottle", seed=0, cache_root=tmp_path / "cache",
                    conditions=dev_conditions(), n_bootstrap=50)(initial_config("classic"))
    result = CliRunner().invoke(app, [
        "agent-case", "--bundle-dir", str(contents.root.parent), "--category", "bottle",
        "--target", "lighting", "--family", "classic", "--cache-dir", str(tmp_path / "cache"),
        "--catalog", str(ROOT / "configs" / "action_catalog_v2.json"),
        "--config-dir", str(ROOT / "configs"), "--out", str(tmp_path / "case")])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["active"][0] == "supervisor.v1" and summary["case_id"].startswith("case_")
    assert (tmp_path / "case" / "decisions.jsonl").is_file()
    assert set(summary["plan"]) <= {"d_illum_gain", "d_illum_flatfield", "d_aug_photometric",
                                    "d_resize_320"}


def test_llm_modes_require_a_replay_dir(contents, tmp_path):
    """ADR-012 / R12: LLM yanıtları her zaman yeniden üretim için saklanır."""
    result = CliRunner().invoke(app, [
        "agent-case", "--bundle-dir", str(contents.root.parent), "--category", "bottle",
        "--target", "lighting", "--cache-dir", str(tmp_path), "--out", str(tmp_path / "c"),
        "--llm", "local"])
    assert result.exit_code != 0 and "replay-dir" in result.output
