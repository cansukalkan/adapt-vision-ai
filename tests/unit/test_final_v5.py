"""Final v5 paketi (DEC-014): eşikler DEC-010 dev_search'ten; eksik ürün varsa paket kurulmaz."""

import pytest

from adapt_vision.domain.errors import AppError
from adapt_vision.evaluation.final import freeze_package, load_frozen_package
from adapt_vision.evaluation.final_v5 import CATEGORIES_V5, build_package_v5


def _search(categories=CATEGORIES_V5):
    cells = [{"candidate": "pc256", "category": c,
              "thresholds": {"youden_dev_search": 0.5, "normal_max": 0.6},
              "dev_confirm": {"auroc": 0.99},
              "confirm_at_youden": {"balanced_accuracy": 0.95}} for c in categories]
    cells.append({"candidate": "v1", "category": "capsule", "thresholds": {}})  # yok sayılır
    return {"cells": cells}


KEYS = {c: f"k-{c}" for c in CATEGORIES_V5}


def test_package_has_three_items_marks_prior_exposure_and_freezes(tmp_path):
    package = build_package_v5(_search(), KEYS, "split", "manifest", "abc1234")
    assert [i["category"] for i in package["items"]] == ["capsule", "tile", "zipper"]
    assert package["decision"] == "DEC-014"
    assert all("DEC-008" in i["prior_final_exposure"] for i in package["items"])
    path = tmp_path / "final_v5.json"
    frozen = freeze_package(package, path)
    assert load_frozen_package(path)["frozen"] == frozen["frozen"]
    with pytest.raises(AppError, match="zaten dondurulmuş"):
        freeze_package(package, path)


def test_missing_category_is_refused():
    with pytest.raises(ValueError, match="eksik"):
        build_package_v5(_search(CATEGORIES_V5[:-1]), KEYS, "s", "m", "c")
