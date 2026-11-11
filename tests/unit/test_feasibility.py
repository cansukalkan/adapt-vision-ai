import pandas as pd
import pytest

from adapt_vision.evaluation.feasibility import MatrixSpec, estimate_matrix


def _pilot():
    return pd.DataFrame([
        {"family": "patchcore", "action_id": "baseline", "status": "ok", "gpu_seconds": 100.0,
         "wall_seconds": 110.0},
        {"family": "patchcore", "action_id": "m_pc_coreset_025", "status": "ok",
         "gpu_seconds": 200.0, "wall_seconds": 210.0},
        {"family": "efficientad", "action_id": "baseline", "status": "ok", "gpu_seconds": 400.0,
         "wall_seconds": 410.0},
        {"family": "efficientad", "action_id": "ead_steps_2500", "status": "ok",
         "gpu_seconds": 100.0, "wall_seconds": 100.0},
        {"family": "any", "action_id": "a_quality_profile", "status": "ok", "gpu_seconds": 0.0,
         "wall_seconds": 5.0},
    ])


def test_estimate_uses_worst_catalog_experiment_with_safety():
    """needs §12.2 / S3 çıkış kapısı: matris fizibilitesi pilot maliyetinden."""
    spec = MatrixSpec()
    est = estimate_matrix(_pilot(), spec).set_index("family")
    pc = est.loc["patchcore"]
    assert pc.experiment_upper_s == pytest.approx(300.0)  # max(100, 200) × 1,5
    assert pc.run_upper_gpu_h == pytest.approx(8 * 3 * 300.0 / 3600)
    assert pc.max_fits_within_budget == 8  # 7200 / (3 × 300)
    assert pc.runs == 10 * 4 * 3
    assert pc.naive_total_gpu_h == pytest.approx(120 * 8 * 3 * 300.0 / 3600)
    ead = est.loc["efficientad"]
    assert ead.experiment_upper_s == pytest.approx(600.0)  # adım ızgarası satırı hariç
    assert not bool(ead.within_budget) and ead.max_fits_within_budget == 4


def test_cpu_rows_fall_back_to_wall_seconds_and_missing_family_errors():
    pilot = pd.DataFrame([{"family": "patchcore", "action_id": "baseline", "status": "ok",
                           "gpu_seconds": 0.0, "wall_seconds": 50.0}])
    est = estimate_matrix(pilot, MatrixSpec(families=("patchcore",)))
    assert est.experiment_upper_s.iloc[0] == pytest.approx(75.0)
    with pytest.raises(ValueError, match="efficientad"):
        estimate_matrix(pilot, MatrixSpec())
