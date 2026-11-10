import pandas as pd
import pytest

from adapt_vision.analysis.error_profile import error_profile


def test_error_profile_counts_fp_fn_per_subgroup():
    pred = pd.DataFrame({
        "category": ["tile"] * 6,
        "source_label": ["good", "good", "good", "crack", "crack", "oil"],
        "label": [0, 0, 0, 1, 1, 1],
        "score": [0.1, 0.6, 0.2, 0.9, 0.3, 0.7],
    })
    prof = error_profile(pred, threshold=0.5).set_index("source_label")
    assert prof.loc["good", ["n", "fp", "fn"]].tolist() == [3, 1, 0]
    assert prof.loc["good", "fp_rate"] == pytest.approx(1 / 3)
    assert pd.isna(prof.loc["good", "fn_rate"])
    assert prof.loc["crack", ["n", "n_positive", "fn"]].tolist() == [2, 2, 1]
    assert prof.loc["oil", "fn_rate"] == 0.0
