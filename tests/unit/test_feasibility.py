import pandas as pd
import pytest

from adapt_vision.evaluation.feasibility import MatrixSpec, estimate_matrix


def _pilot():
    return pd.DataFrame([
        {"family": "patchcore", "action_id": "baseline", "status": "ok", "gpu_seconds": 100.0,
         "wall_seconds": 110.0},
        {"family": "patchcore", "action_id": "m_pc_coreset_010", "status": "ok",
         "gpu_seconds": 200.0, "wall_seconds": 210.0},
        {"family": "efficientad", "action_id": "baseline", "status": "ok", "gpu_seconds": 1000.0,
         "wall_seconds": 1010.0},
        {"family": "efficientad", "action_id": "ead_steps_2500", "status": "ok",
         "gpu_seconds": 100.0, "wall_seconds": 100.0},
        {"family": "any", "action_id": "a_quality_profile", "status": "ok", "gpu_seconds": 0.0,
         "wall_seconds": 5.0},
    ])


def test_budget_unit_is_one_category_and_worst_vs_expected():
    """needs §12.2 / protokol §4: bütçe politika × kategori × koşul × seed başınadır."""
    est = estimate_matrix(_pilot(), MatrixSpec()).set_index("family")
    pc = est.loc["patchcore"]
    assert pc.experiment_upper_s == pytest.approx(300.0)  # max(100, 200) × 1,5
    assert pc.experiment_mean_s == pytest.approx(225.0)  # ort(100, 200) × 1,5
    assert pc.run_worst_gpu_h == pytest.approx(8 * 300.0 / 3600)
    assert pc.run_expected_gpu_h == pytest.approx(8 * 225.0 / 3600)
    assert bool(pc.within_budget_worst) and pc.max_fits_worst == 24  # 7200 / 300
    assert pc.runs == 10 * 3 * 4 * 3
    assert pc.naive_total_gpu_h == pytest.approx(360 * 8 * 225.0 / 3600)
    ead = est.loc["efficientad"]
    assert ead.experiment_upper_s == pytest.approx(1500.0)  # adım ızgarası satırı hariç
    assert not bool(ead.within_budget_worst) and not bool(ead.within_budget_expected)
    assert ead.max_fits_worst == 4


def test_cpu_rows_fall_back_to_wall_seconds_and_missing_family_errors():
    pilot = pd.DataFrame([{"family": "patchcore", "action_id": "baseline", "status": "ok",
                           "gpu_seconds": 0.0, "wall_seconds": 50.0}])
    est = estimate_matrix(pilot, MatrixSpec(families=("patchcore",)))
    assert est.experiment_upper_s.iloc[0] == pytest.approx(75.0)
    with pytest.raises(ValueError, match="efficientad"):
        estimate_matrix(pilot, MatrixSpec())
