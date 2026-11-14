import csv
import json

import pytest

pytest.importorskip("anomalib")

from adapt_vision.domain.policy import QualitySignal  # noqa: E402
from adapt_vision.execution.catalog import catalog_sha256  # noqa: E402
from adapt_vision.policies.campaign import Block, blocks_from_manifest, run_campaign  # noqa: E402
from tests.fixtures.experiments import CATALOG, ROOT  # noqa: E402
from tests.unit.test_dbade import FakeAdvisor  # noqa: E402
from tests.unit.test_runner import FakeEvaluator  # noqa: E402

BUDGET = {"wall_seconds": 7200.0, "llm_input_tokens": 60000.0, "llm_output_tokens": 60000.0}


def campaign(tmp_path, blocks, evaluators, advisors, lines):
    def make_evaluator(category, seed):
        return evaluators.setdefault((category, seed), FakeEvaluator())

    def make_advisor(policy_id, category, target, seed, out):
        adv = FakeAdvisor({(): ("d_illum_gain", "m_pc_coreset_005")})
        advisors.append((policy_id, out))
        return adv

    return run_campaign(
        blocks, catalog=CATALOG, catalog_sha256=catalog_sha256(CATALOG), budget=BUDGET,
        out_root=tmp_path / "runs", summary_path=tmp_path / "summary.csv",
        make_evaluator=make_evaluator,
        make_analyze=lambda c, t: (lambda: QualitySignal(target=t, status="no_drift",
                                                         n_images=10)),
        make_advisor=make_advisor, log=lines.append)


def test_campaign_runs_matrix_writes_summary_and_resumes(tmp_path):
    """PB-33: sıralı matris; özet her koşuda yazılır; yeniden çağrıda biten koşular atlanır."""
    blocks = [Block("capsule", 1, ("e0", "b0", "b5"), ("lighting",)),
              Block("tile", 0, ("e0",), ("clean", "lighting"))]
    evaluators, advisors, lines = {}, [], []
    rows = campaign(tmp_path, blocks, evaluators, advisors, lines)
    assert [(r["category"], r["target"], r["policy"]) for r in rows] == [
        ("capsule", "lighting", "e0"), ("capsule", "lighting", "b0"),
        ("capsule", "lighting", "b5"), ("tile", "clean", "e0"), ("tile", "lighting", "e0")]
    assert not any(r["reused"] for r in rows) and len(lines) == 5 and "[5/5]" in lines[-1]
    assert advisors == [("b5", tmp_path / "runs" / "capsule" / "seed1" / "lighting" / "b5" /
                         "cases")]
    saved = list(csv.DictReader((tmp_path / "summary.csv").open(encoding="utf-8")))
    assert len(saved) == 5 and saved[2]["policy"] == "b5"

    runs_before = {k: list(v.runs) for k, v in evaluators.items()}
    again = campaign(tmp_path, blocks, evaluators, advisors, lines)
    assert all(r["reused"] for r in again) and len(advisors) == 1
    assert {k: v.runs for k, v in evaluators.items()} == runs_before  # yeni deney yok


def test_blocks_follow_frozen_manifest_order():
    manifest = json.loads((ROOT / "configs" / "freeze" / "protocol_freeze_v2.json")
                          .read_text(encoding="utf-8"))
    order = [("capsule", 1), ("tile", 0), ("metal_nut", 0), ("capsule", 2), ("capsule", 0)]
    blocks = blocks_from_manifest(manifest["matrix"]["runs"], order)
    assert [(b.category, b.seed) for b in blocks] == order
    assert len(blocks[0].policies) == 10 and blocks[1].policies == ("e0", "e1", "e2", "b0", "b5")
    with pytest.raises(ValueError):
        blocks_from_manifest(manifest["matrix"]["runs"], order[:-1])
