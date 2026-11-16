import json

import pytest

from adapt_vision.domain.errors import AppError
from adapt_vision.experiments import protocol as proto


def _draft(tmp_path, budget=100.0):
    (tmp_path / "configs/actions").mkdir(parents=True)
    (tmp_path / "configs/protocol").mkdir(parents=True)
    (tmp_path / "configs/actions/catalog_v1.json").write_text("{}", encoding="utf-8")
    (tmp_path / "configs/protocol/cal.json").write_text("{}", encoding="utf-8")
    (tmp_path / "configs/protocol/priors.json").write_text("{}", encoding="utf-8")
    path = tmp_path / "configs/protocol/protocol.json"
    path.write_text(json.dumps({
        "protocol_id": "p", "status": "draft", "frozen": None,
        "budget": {"nominal_budget_seconds": budget},
        "cost_calibration_file": "configs/protocol/cal.json",
        "priors_file": "configs/protocol/priors.json"}), encoding="utf-8")
    return path


def test_draft_protocol_cannot_run_the_matrix(tmp_path):
    path = _draft(tmp_path)
    with pytest.raises(AppError, match="dondurulmamış"):
        proto.require_frozen(path, tmp_path)


def test_protocol_without_a_budget_cannot_be_frozen(tmp_path):
    with pytest.raises(AppError, match="Nominal bütçe"):
        proto.freeze(_draft(tmp_path, budget=None), tmp_path)


def test_frozen_protocol_verifies_and_cannot_be_frozen_twice(tmp_path):
    path = _draft(tmp_path)
    frozen = proto.freeze(path, tmp_path, split_sha256="s")
    assert frozen["status"] == "frozen" and proto.verify(frozen, tmp_path) == []
    assert proto.require_frozen(path, tmp_path)["frozen"]["split_sha256"] == "s"
    with pytest.raises(AppError):
        proto.freeze(path, tmp_path)


def test_changes_after_freezing_are_detected(tmp_path):
    path = _draft(tmp_path)
    proto.freeze(path, tmp_path)
    (tmp_path / "configs/protocol/priors.json").write_text('{"x": 1}', encoding="utf-8")
    assert any("priors" in p for p in proto.verify(proto.load_protocol(path), tmp_path))
    data = proto.load_protocol(path)
    data["budget"]["nominal_budget_seconds"] = 999
    assert any("içeriği" in p for p in proto.verify(data, tmp_path))
