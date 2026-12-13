"""DEC-018: değerlendiriciler arası uyum (kappa) ve yönlendirme ölçüm kuralları."""

import importlib.util
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cohen_kappa_known_values():
    study = _load("rater_study")
    assert study.cohen_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == pytest.approx(1.0)
    assert study.cohen_kappa([1, 1, 0, 0], [1, 0, 1, 0]) == pytest.approx(0.0)
    # 10 vaka: 4 ortak "kusurlu", 4 ortak "sağlam", 2 ayrışma → po 0,8, pe 0,5 → 0,6
    a = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
    b = [1, 1, 1, 1, 0, 1, 0, 0, 0, 0]
    assert study.cohen_kappa(a, b) == pytest.approx(0.6)
    assert study.landis_koch(0.6) == "orta" and study.landis_koch(0.85) == "neredeyse tam"


def test_fleiss_kappa_perfect_and_chance():
    study = _load("rater_study")
    assert study.fleiss_kappa([[3, 0], [0, 3], [3, 0], [0, 3]]) == pytest.approx(1.0)
    assert study.fleiss_kappa([[2, 1], [1, 2], [2, 1], [1, 2]]) < 0


def test_routing_rules_match_the_preregistration():
    routing = _load("hitl_routing")
    row = {"score": 2.0, "threshold": 1.0, "classic_above": True, "tta_consistent": True}
    assert not routing.route(row, "R1") and not routing.route(row, "R0")
    assert routing.route({**row, "classic_above": False}, "R1")        # çelişki
    assert not routing.route({**row, "classic_above": False}, "R0")    # R0 bakmaz
    assert routing.route({**row, "score": 1.1}, "R0")                  # bant
    assert routing.route({**row, "tta_consistent": False}, "R2")
    rows = [{**row, "score": 1.1, "y": 0}, {**row, "y": 1}, {**row, "y": 1}]
    cell = routing._cell(rows, "R1")
    assert cell["n"] == 3 and cell["n_auto"] == 2 and cell["auto_accuracy"] == 1.0
    assert cell["v3_errors"] == 1 and cell["errors_routed_to_human"] == 1
