import json

import pytest
from typer.testing import CliRunner

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.policy import PolicyRunSpec
from adapt_vision.execution.catalog import catalog_sha256
from adapt_vision.execution.evaluator import CachedEvaluator
from adapt_vision.execution.quality_signal import quality_signal
from adapt_vision.interfaces.cli import app
from adapt_vision.policies.registry import build_policy
from adapt_vision.policies.runner import run_policy
from tests.fixtures.experiments import CATALOG, ROOT


@pytest.mark.parametrize("policy_id", ["e1", "b6", "b2"])
def test_policy_runs_end_to_end_with_shared_cache_and_replay(contents, tmp_path, policy_id):
    """needs §22 H7: ajanlardan bağımsız deney platformu; ortak önbellek ve yeniden oynatma."""
    spec = PolicyRunSpec(policy_id=policy_id, family="classic", category="bottle",
                         target="lighting", seed=0, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"wall_seconds": 1e6}, max_fits=3)
    ev = CachedEvaluator(contents, category="bottle", seed=0, cache_root=tmp_path / "cache",
                         conditions=dev_conditions(), n_bootstrap=50)

    def analyze():
        return quality_signal(contents, category="bottle", target="lighting")

    out = tmp_path / policy_id
    first = run_policy(spec, build_policy(policy_id), catalog=CATALOG, evaluate=ev, out_dir=out,
                       analyze=analyze)
    assert 1 <= first.n_fits <= 3 and first.spent["wall_seconds"] > 0
    assert (out / "result.json").is_file() and (out / "trace.jsonl").is_file()
    again = run_policy(spec, build_policy(policy_id), catalog=CATALOG, evaluate=ev, out_dir=out,
                       analyze=analyze)
    assert [s.action_ids for s in again.steps] == [s.action_ids for s in first.steps]
    assert all(s.cache_hit for s in again.steps if s.kind == "fit")


def test_policy_run_cli_e0(contents, tmp_path):
    result = CliRunner().invoke(app, [
        "policy-run", "--bundle-dir", str(contents.root.parent), "--category", "bottle",
        "--target", "clean", "--policy", "e0", "--family", "classic",
        "--catalog", str(ROOT / "configs" / "action_catalog_v2.json"),
        "--cache-dir", str(tmp_path / "cache"), "--out", str(tmp_path / "run"),
        "--budget", "wall_seconds=1000"])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["stop_reason"] == "policy_stop" and summary["n_fits"] == 0


@pytest.mark.parametrize("policy_id", ["b3", "b4", "b5"])
def test_agent_policy_cli_runs_with_rule_fallback_and_writes_cases(contents, tmp_path, policy_id):
    """DEC-005: B3–B5 uçtan uca; aday kaynağı ajan vakası, vakalar koşu altında saklanır."""
    out = tmp_path / "run"
    result = CliRunner().invoke(app, [
        "policy-run", "--bundle-dir", str(contents.root.parent), "--category", "bottle",
        "--target", "lighting", "--policy", policy_id, "--family", "classic",
        "--catalog", str(ROOT / "configs" / "action_catalog_v2.json"),
        "--config-dir", str(ROOT / "configs"), "--cache-dir", str(tmp_path / "cache"),
        "--out", str(out), "--budget", "wall_seconds=1000000",
        "--budget", "llm_input_tokens=60000", "--budget", "llm_output_tokens=60000",
        "--max-fits", "2"])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["n_fits"] <= 2 and summary["stop_reason"] in (
        "policy_stop", "max_fits", "patience", "no_feasible_action", "budget_exhausted")
    assert (out / "cases" / "case_01" / "case.json").is_file()
    assert summary["spent"]["llm_input_tokens"] == 0  # kural kipi: LLM çağrısı yok
