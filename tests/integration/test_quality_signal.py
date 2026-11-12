from adapt_vision.analysis.drift import DriftConfig
from adapt_vision.execution.quality_signal import quality_signal


def test_relative_signal_compares_dev_with_its_clean_self(contents):
    """DEC-004 §1: göreli drift yalnız dev_search kullanır; temiz hedefte uygulanmaz."""
    idx = contents.index
    n_dev = int(((idx.category == "bottle") & (idx.split == "dev_search")).sum())
    sig = quality_signal(contents, category="bottle", target="lighting")
    assert sig.n_images == n_dev and sig.status == "insufficient_samples"
    assert set(sig.per_condition) == {"lighting_s1", "lighting_s2"}
    loose = quality_signal(contents, category="bottle", target="lighting",
                           config=DriftConfig(min_samples=2))
    assert loose.status in ("drift", "no_drift")
    assert quality_signal(contents, category="bottle", target="clean").status == "not_applicable"
