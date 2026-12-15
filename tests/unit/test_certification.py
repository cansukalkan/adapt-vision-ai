"""DEC-021: Kendini Kanıtlayan Sistem (e-süreci, denetim seçimi) ve Görüntü Bekçisi."""

import numpy as np
import pytest

from adapt_vision.agents import certification as cert
from adapt_vision.vision.image_guard import CategoryStats, ImageGuard, embed


def test_audit_selection_is_deterministic_and_close_to_the_rate():
    ids = [f"case_{i:05d}" for i in range(20000)]
    picked = [cert.audit_selected(i, 0.10) for i in ids]
    assert picked == [cert.audit_selected(i, 0.10) for i in ids]
    assert 0.09 < sum(picked) / len(ids) < 0.11
    assert not any(cert.audit_selected(i, 0.0) for i in ids[:100])
    assert all(cert.audit_selected(i, 1.0) for i in ids[:100])


def test_evidence_starts_at_one_and_an_error_cuts_it():
    assert cert.evidence([]) == 1.0
    assert cert.evidence([0] * 50) > 1.0
    assert cert.evidence([0] * 50 + [1]) < cert.evidence([0] * 50)


def test_needed_clean_audits_reach_the_threshold_exactly():
    for history in ([], [0] * 100, [0] * 100 + [1]):
        n = cert.needed_clean(history)
        assert n is not None and n > 0
        assert cert.evidence(history + [0] * n) >= 1 / cert.DELTA
        assert cert.evidence(history + [0] * (n - 1)) < 1 / cert.DELTA
    assert cert.needed_clean([0] * 2000) == 0


def test_false_certification_stays_below_delta_when_true_rate_is_alpha():
    rng = np.random.default_rng(1)
    hits = 0
    for _ in range(200):
        stream = (rng.random(3000) < cert.ALPHA).astype(int).tolist()
        hits += cert.path(stream)["first_certified_at"] is not None
    assert hits / 200 <= 0.10  # δ = %5; küçük örnekte gevşek sınır


def test_status_reports_lab_production_and_need():
    st = cert.status([0] * 10 + [1], [0, 0], pending=3, band="R1b")
    assert st["lab"] == {"n": 11, "errors": 1}
    assert st["production"]["n"] == 2 and st["production"]["pending"] == 3
    assert st["certified"] is False and st["threshold"] == pytest.approx(20.0)
    assert st["needed_clean_audits"] == cert.needed_clean([0] * 10 + [1, 0, 0])


def test_guard_flags_out_of_distribution_and_memorized_images(tmp_path):
    rng = np.random.default_rng(0)
    train = {f"t{i}": rng.normal(size=(16, 4)) for i in range(40)}
    feats = {**train, "odd": rng.normal(size=(16, 4)) * 8 + 5, "fresh": rng.normal(size=(16, 4))}

    def features(path):
        return feats[str(path)]

    guard = ImageGuard(features, lambda c: list(train), tmp_path, "enc")
    raw_train = guard.raw("t0", "x")
    raw_odd = guard.raw("odd", "x")
    raw_fresh = guard.raw("fresh", "x")
    assert raw_train["nearest"] == pytest.approx(0.0, abs=1e-9)
    assert raw_odd["ood"] > raw_fresh["ood"]
    guard._config = {"ood_threshold": 2.0, "memo_threshold": 0.5,
                     "categories": {"x": {"median_ood": raw_fresh["ood"],
                                          "median_nearest": raw_fresh["nearest"]}}}
    assert guard.check("odd", "x")["flags"] == ["ood"]
    assert "memorized" in guard.check("t0", "x")["flags"]
    assert guard.check("fresh", "x")["flags"] == []
    assert guard.check("fresh", "y")["checked"] is False
    # İstatistikler önbelleğe yazılır ve geri okunur
    again = ImageGuard(features, lambda c: list(train), tmp_path, "enc")
    assert again.raw("odd", "x")["ood"] == pytest.approx(raw_odd["ood"], rel=1e-4)


def test_embedding_is_mean_and_std():
    f = np.array([[1.0, 2.0], [3.0, 6.0]])
    assert embed(f).tolist() == [2.0, 4.0, 1.0, 2.0]
    stats = CategoryStats.fit(np.random.default_rng(0).normal(size=(30, 4)))
    assert stats.ood(stats.mean) == pytest.approx(0.0, abs=1e-9)
