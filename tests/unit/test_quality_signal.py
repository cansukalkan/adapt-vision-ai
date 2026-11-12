import pandas as pd

from adapt_vision.analysis.drift import DriftReport
from adapt_vision.execution.quality_signal import combine

FEATURES = ("blur_laplacian_var", "brightness_mean")


def _report(status, drifted=()):
    table = pd.DataFrame({"feature": list(FEATURES), "drifted": [f in drifted for f in FEATURES]})
    return DriftReport(status, 53, 53, table)


def test_combine_unions_drifted_features_across_severities():
    """DEC-004 §1: iki dev şiddeti ayrı sınanır; sinyal birleşimdir."""
    sig = combine("lighting", {"lighting_s1": _report("no_drift"),
                               "lighting_s2": _report("drift", ("brightness_mean",))}, 53)
    assert sig.status == "drift" and sig.drifted_features == ("brightness_mean",)
    assert sig.per_condition == {"lighting_s1": "no_drift", "lighting_s2": "drift"}
    assert sig.n_images == 53


def test_combine_insufficient_and_no_drift():
    mixed = {"blur_s1": _report("insufficient_samples"), "blur_s2": _report("no_drift")}
    assert combine("blur", mixed, 9).status == "insufficient_samples"
    assert combine("blur", {"blur_s1": _report("no_drift")}, 53).status == "no_drift"
