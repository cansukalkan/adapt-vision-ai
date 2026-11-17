"""v3 final paketi ve ölçücüsü — gerçek final alanı olmadan, sentetik verilerle."""

from pathlib import Path

import pytest

from adapt_vision.evaluation.final import freeze_package, load_frozen_package
from adapt_vision.evaluation.final_v3 import CATEGORIES_V3, V3FinalScorer, build_package_v3


def _search(chosen="pc256"):
    cells = []
    for candidate in ("pc256", "v1"):
        for category in CATEGORIES_V3:
            cells.append({"candidate": candidate, "category": category,
                          "thresholds": {"youden_dev_search": 0.5, "normal_max": 0.6},
                          "dev_confirm": {"auroc": 0.9},
                          "confirm_at_youden": {"balanced_accuracy": 0.85}})
    return {"selection": {"chosen": chosen, "reason": "test"}, "cells": cells}


def _keys():
    return {(m, c): f"{m}-{c}" for m in ("pc256", "v1") for c in CATEGORIES_V3}


def test_package_lists_chosen_and_comparison_and_freezes(tmp_path):
    package = build_package_v3(_search(), _keys(), "split", "manifest", "50bfe58")
    assert [i["item_id"] for i in package["items"]][:2] == ["pc256|screw", "v1|screw"]
    assert {i["role"] for i in package["items"]} == {"ana", "karşılaştırma"}
    path = tmp_path / "final_v3.json"
    frozen = freeze_package(package, path)
    assert load_frozen_package(path)["frozen"] == frozen["frozen"]
    tampered = path.read_text(encoding="utf-8").replace('"youden_dev_search": 0.5',
                                                        '"youden_dev_search": 0.4', 1)
    path.write_text(tampered, encoding="utf-8")
    with pytest.raises(Exception, match="değişmiş"):
        load_frozen_package(path)


def test_package_refuses_other_selection():
    with pytest.raises(ValueError):
        build_package_v3(_search("pc320"), _keys(), "s", "m", "c")


ENTRIES = [(f"screw/test/{d}/{i:03}.png", {"is_anomaly": d != "good", "defect_type": d})
           for d, n in (("good", 4), ("thread_top", 3), ("scratch_head", 3)) for i in range(n)]
SCORES = {"good": 0.2, "thread_top": 0.9, "scratch_head": 0.4}


def _scorer(key="pc256-screw"):
    def model_for(model, category):
        return (lambda path: SCORES[path.parts[-2]], key)

    return V3FinalScorer(Path("/final"), lambda c: ENTRIES, model_for)


ITEM = {"item_id": "pc256|screw", "model": "pc256", "category": "screw", "role": "ana",
        "bank_key": "pc256-screw", "thresholds": {"youden_dev_search": 0.5, "normal_max": 0.3}}


def test_scorer_uses_frozen_thresholds_and_reports_by_defect():
    result = _scorer().evaluate(ITEM)
    m = result["at_youden"]
    assert m["confusion"] == {"tp": 3, "fn": 3, "fp": 0, "tn": 4}  # scratch_head 0,4 < 0,5
    assert result["by_defect"]["thread_top"]["recall"] == 1.0
    assert result["by_defect"]["scratch_head"]["recall"] == 0.0
    assert result["at_normal_max"]["recall"] == 1.0  # 0,3 eşiğinde ikisi de yakalanır
    assert result["image"]["auroc"] == 1.0


def test_scorer_stops_when_bank_differs_from_package():
    with pytest.raises(RuntimeError, match="banka anahtarı"):
        _scorer(key="başka").evaluate(ITEM)
