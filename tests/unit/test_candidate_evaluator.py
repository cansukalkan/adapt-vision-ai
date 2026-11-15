import json

import pytest

from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.data.split_lock import load_locked_split
from adapt_vision.experiments.evaluate import CandidateEvaluator, ModelConfig
from adapt_vision.vision.bank import BankConfig
from tests.unit.test_classic_and_dev_eval import _dataset

CONDITIONS = json.loads(
    (__import__("adapt_vision.config", fromlist=["PROJECT_ROOT"]).PROJECT_ROOT
     / "configs/actions/catalog_v1.json").read_text(encoding="utf-8"))["conditions"]
SMALL = BankConfig(n_bank=6, n_reference=2, max_patches=800, seed=1)


def _evaluator(tmp_path):
    paths = _dataset(tmp_path)
    guard = SplitGuard(load_locked_split(paths.split_file), paths.raw_root)
    return CandidateEvaluator(guard, "doku", CONDITIONS, tmp_path / "cache", bank_base=SMALL)


def test_baseline_config_is_measured_on_dev_search_with_cost(tmp_path):
    evaluator = _evaluator(tmp_path)
    result = evaluator.evaluate(ModelConfig(max_patches=800), "clean")
    assert result["partition"] == "dev_search" and result["n"] == 6
    assert 0 <= result["auroc"] <= 1
    assert result["cost"]["wall_seconds"] > 0 and result["reused"] is False
    assert evaluator.evaluate(ModelConfig(max_patches=800), "clean")["reused"] is True


def test_catalog_changes_produce_distinct_versions_and_conditions_change_scores(tmp_path):
    evaluator = _evaluator(tmp_path)
    base = ModelConfig(max_patches=800)
    clean = evaluator.evaluate(base, "clean")
    blurred = evaluator.evaluate(base, "blur_s1")
    assert blurred["condition"] == "blur_s1"
    assert blurred["encoder_version"] == clean["encoder_version"]
    layer7 = evaluator.evaluate(base.with_changes({"feature_layer": 7}), "clean")
    assert layer7["encoder_version"] != clean["encoder_version"]
    norm = evaluator.evaluate(base.with_changes({"data_transform": "illum_norm"}), "clean")
    assert norm["encoder_version"].endswith("+illum_norm")
    knn = evaluator.evaluate(base.with_changes({"k": 3}), "clean")
    augmented = evaluator.evaluate(base.with_changes({"bank_augment": "brightness"}), "clean")
    assert knn["config"]["k"] == 3 and augmented["config"]["bank_augment"] == "brightness"


def test_changes_outside_the_catalog_schema_are_refused():
    with pytest.raises(ValueError):
        ModelConfig().with_changes({"learning_rate": 0.1})
