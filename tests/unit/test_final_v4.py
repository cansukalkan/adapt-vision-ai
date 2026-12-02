"""Final v4 paketi (DEC-013): eksik ürün ya da değişmiş banka varsa paket kurulmaz."""

import pytest

from adapt_vision.domain.errors import AppError
from adapt_vision.evaluation.final import freeze_package, load_frozen_package
from adapt_vision.evaluation.final_v4 import CATEGORIES_V4, build_package_v4


def _dev(categories=CATEGORIES_V4):
    return {"cells": [{"category": c, "bank_key": f"k-{c}",
                       "thresholds": {"youden_dev_search": 0.5, "normal_max": 0.6},
                       "dev_confirm": {"auroc": 0.99},
                       "confirm_at_youden": {"balanced_accuracy": 0.95}} for c in categories]}


KEYS = {c: f"k-{c}" for c in CATEGORIES_V4}


def test_package_has_nine_items_with_dev_thresholds_and_freezes(tmp_path):
    package = build_package_v4(_dev(), KEYS, "split", "manifest", "93ea4ea")
    assert [i["category"] for i in package["items"]] == list(CATEGORIES_V4)
    assert all(i["thresholds"]["youden_dev_search"] == 0.5 for i in package["items"])
    assert package["decision"] == "DEC-013"
    path = tmp_path / "final_v4.json"
    frozen = freeze_package(package, path)
    assert load_frozen_package(path)["frozen"] == frozen["frozen"]
    with pytest.raises(AppError, match="zaten dondurulmuş"):  # ikinci dondurma reddedilir
        freeze_package(package, path)


def test_missing_category_or_changed_bank_is_refused():
    with pytest.raises(ValueError, match="eksik"):
        build_package_v4(_dev(CATEGORIES_V4[:-1]), KEYS, "s", "m", "c")
    with pytest.raises(ValueError, match="banka"):
        build_package_v4(_dev(), {**KEYS, "grid": "başka"}, "s", "m", "c")
