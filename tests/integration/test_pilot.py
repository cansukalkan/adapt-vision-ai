from datetime import UTC, datetime

import pandas as pd
import pytest

from adapt_vision.domain.actions import ActionCatalog, ActionSpec
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.execution.catalog import build_catalog_v1, initial_config
from adapt_vision.execution.pilot import (
    PILOT_COLUMNS,
    freeze_from_pilot,
    pilot_plan,
    run_pilot,
    upper_costs_from_pilot,
)

NOW = datetime(2026, 11, 10, tzinfo=UTC)
D, STOP, A = ActionFamily.DATA, ActionFamily.STOP, ActionFamily.ANALYSIS


def _small_catalog():
    return ActionCatalog(version="t", actions=(
        ActionSpec(id="d_illum_gain", family=D, description="x", expensive=True,
                   changes={"preprocess.illumination": "gain_normalize"}),
        ActionSpec(id="d_small", family=D, description="x", expensive=True,
                   changes={"model.image_size": 24}),
        ActionSpec(id="a_quality_profile", family=A, description="x", expensive=False),
        ActionSpec(id="a_error_subgroups", family=A, description="x", expensive=False),
        ActionSpec(id="stop", family=STOP, description="x", expensive=False),
    ))


def test_pilot_plan_has_baseline_applicable_actions_and_step_grid():
    pytest.importorskip("anomalib")
    plan = pilot_plan(build_catalog_v1(), ("patchcore", "efficientad"), ead_step_grid=(2500,))
    ids = {(f, a) for f, a, _ in plan}
    assert ("patchcore", "baseline") in ids and ("patchcore", "m_pc_coreset_001") in ids
    assert ("patchcore", "m_ead_medium") not in ids
    assert ("efficientad", "ead_steps_2500") in ids and ("efficientad", "d_resize_320") in ids
    assert not any(a.startswith(("a_", "stop")) for _, a, _ in plan)
    grid = next(c for f, a, c in plan if a == "ead_steps_2500")
    assert grid.model["train_steps"] == 2500
    base_steps = initial_config("efficientad").model["train_steps"]
    again = pilot_plan(build_catalog_v1(), ("efficientad",), ead_step_grid=(2500, base_steps))
    assert f"ead_steps_{base_steps}" not in {a for _, a, _ in again}  # baseline ile aynı koşu


def test_run_pilot_measures_every_run_and_resumes(contents, tmp_path, monkeypatch):
    """needs §11.2: pilot her pahalı eylemi bir kez ölçer; kopmada tamamlananlar tekrarlanmaz."""
    out = tmp_path / "pilot"
    table = run_pilot(contents, category="bottle", catalog=_small_catalog(),
                      families=("classic",), seed=0, out_dir=out, n_bootstrap=50)
    assert list(table.columns) == PILOT_COLUMNS
    assert set(table.action_id) == {"baseline", "d_illum_gain", "d_small", "a_quality_profile",
                                    "a_error_subgroups"}
    assert (table.status == "ok").all() and (table.wall_seconds >= 0).all()
    assert pd.read_csv(out / "pilot_costs.csv").shape == table.shape

    import adapt_vision.execution.experiment as exp

    monkeypatch.setattr(exp, "run_experiment", lambda *a, **k: pytest.fail("yeniden koştu"))
    again = run_pilot(contents, category="bottle", catalog=_small_catalog(),
                      families=("classic",), seed=0, out_dir=out, n_bootstrap=50)
    assert set(again.action_id) == set(table.action_id)


def test_upper_costs_take_worst_family_and_freeze_catalog():
    pilot = pd.DataFrame([
        {"family": "patchcore", "action_id": "d_illum_gain", "status": "ok", "gpu_seconds": 10.0,
         "cpu_seconds": 1.0, "wall_seconds": 12.0, "storage_bytes": 100},
        {"family": "efficientad", "action_id": "d_illum_gain", "status": "failed",
         "gpu_seconds": 40.0, "cpu_seconds": 2.0, "wall_seconds": 41.0, "storage_bytes": 50},
        {"family": "patchcore", "action_id": "d_small", "status": "ok", "gpu_seconds": 5.0,
         "cpu_seconds": 1.0, "wall_seconds": 6.0, "storage_bytes": 10},
        {"family": "any", "action_id": "a_quality_profile", "status": "ok", "gpu_seconds": 0.0,
         "cpu_seconds": 3.0, "wall_seconds": 3.0, "storage_bytes": 0},
    ])
    costs = upper_costs_from_pilot(pilot, _small_catalog())
    assert costs["d_illum_gain"] == {"gpu_seconds": 40.0, "cpu_seconds": 2.0,
                                     "wall_seconds": 41.0, "storage_bytes": 100.0}
    frozen = freeze_from_pilot(_small_catalog(), pilot, now=NOW, pilot_ref="p", safety=1.5)
    assert frozen.frozen_at == NOW and frozen.get("d_small").upper_cost["gpu_seconds"] == 7.5
    assert frozen.get("a_quality_profile").upper_cost["cpu_seconds"] == 4.5


def test_freeze_for_search_family_drops_other_family_model_actions():
    """DEC-003: yalnız arama ailesine uygulanabilen D/M eylemleri dondurulur; A ve stop kalır."""
    pytest.importorskip("anomalib")
    catalog = build_catalog_v1()
    ids = {a.id for a in catalog.actions}
    pilot = pd.DataFrame([{"family": "patchcore", "action_id": a, "status": "ok",
                           "gpu_seconds": 1.0, "cpu_seconds": 1.0, "wall_seconds": 1.0,
                           "storage_bytes": 1} for a in sorted(ids)])
    with pytest.raises(ValueError, match="m_ead_medium"):
        freeze_from_pilot(catalog, pilot[~pilot.action_id.str.startswith("m_ead")],
                          now=NOW, pilot_ref="p")
    frozen = freeze_from_pilot(catalog, pilot[~pilot.action_id.str.startswith("m_ead")],
                               now=NOW, pilot_ref="p", families=("patchcore",))
    kept = {a.id for a in frozen.actions}
    assert kept == ids - {"m_ead_medium", "m_ead_steps_long"}
    assert {"a_quality_profile", "a_error_subgroups", "stop", "d_resize_320"} <= kept
