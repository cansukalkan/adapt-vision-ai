from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.domain.actions import ActionSpec
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.execution.catalog import (
    EAD_BASE_STEPS,
    ExperimentConfig,
    applicable,
    apply_action,
    build_catalog,
    catalog_sha256,
    freeze,
    initial_config,
    with_upper_costs,
)

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_catalog_covers_all_action_families():
    """needs §11.1: D, M, A ve Stop aileleri; M eylemleri bir model ailesine bağlı."""
    cat = build_catalog()
    families = {a.family for a in cat.actions}
    assert families == set(ActionFamily) and cat.version == "actions_v2"
    assert all(a.model_family for a in cat.actions if a.family is ActionFamily.MODEL)
    assert all(not a.expensive for a in cat.actions if a.family is ActionFamily.ANALYSIS)
    assert catalog_sha256(cat) == catalog_sha256(build_catalog())
    assert cat.frozen_at is None


def test_initial_configs_and_keys():
    pc, ead = initial_config("patchcore"), initial_config("efficientad")
    assert pc.model == {"coreset_ratio": 0.01}  # DEC-006: PatchCore-%1
    assert ead.model == {"train_steps": EAD_BASE_STEPS}
    assert pc.key() == initial_config("patchcore").key() and pc.key() != ead.key()


def test_applicability_follows_model_family():
    cat = build_catalog()
    assert applicable(cat.get("m_pc_coreset_005"), "patchcore")
    assert not applicable(cat.get("m_pc_coreset_005"), "efficientad")
    assert applicable(cat.get("d_illum_gain"), "efficientad")
    assert not applicable(cat.get("a_quality_profile"), "patchcore")
    assert not applicable(cat.get("stop"), "patchcore")


def test_apply_action_changes_only_declared_fields():
    pytest.importorskip("anomalib")
    cat = build_catalog()
    pc = initial_config("patchcore")
    m = apply_action(pc, cat.get("m_pc_coreset_005"))
    assert m.model == {"coreset_ratio": 0.05} and m.preprocess == pc.preprocess
    assert m.key() != pc.key()
    d = apply_action(initial_config("efficientad"), cat.get("d_illum_flatfield"))
    assert d.preprocess.illumination == "flatfield" and d.model == {"train_steps": EAD_BASE_STEPS}
    with pytest.raises(ValueError, match="uygulanamaz"):
        apply_action(pc, cat.get("m_ead_medium"))
    with pytest.raises(ValueError, match="uygulanamaz"):
        apply_action(pc, cat.get("stop"))
    bad = ActionSpec(id="bad", family=ActionFamily.MODEL, description="x",
                     model_family="patchcore", changes={"model.coreset_ratio": "çok"},
                     expensive=True)
    with pytest.raises(ValidationError):
        apply_action(pc, bad)


def test_upper_costs_and_freeze():
    """needs §11.1: katalog pilot bitiminde maliyet üst tahminleriyle dondurulur."""
    cat = build_catalog()
    expensive = [a.id for a in cat.actions if a.expensive]
    costs = {aid: {"gpu_seconds": 100.0, "wall_seconds": 110.0} for aid in expensive}
    with pytest.raises(ValueError, match="eksik"):
        freeze(with_upper_costs(cat, dict(list(costs.items())[:1])), now=NOW, pilot_ref="p")
    priced = with_upper_costs(cat, costs, safety=1.5)
    assert priced.get(expensive[0]).upper_cost == {"gpu_seconds": 150.0, "wall_seconds": 165.0}
    frozen = freeze(priced, now=NOW, pilot_ref="pilot_capsule_seed0")
    assert frozen.frozen_at == NOW and frozen.pilot_ref == "pilot_capsule_seed0"
    assert catalog_sha256(frozen) != catalog_sha256(cat)
    with pytest.raises(ValueError, match="zaten"):
        freeze(frozen, now=NOW, pilot_ref="p")
    with pytest.raises(ValueError):
        with_upper_costs(cat, costs, safety=0.5)
    with pytest.raises(ValidationError):
        with_upper_costs(cat, {expensive[0]: {"dollars": 1.0}})


def test_experiment_config_is_frozen():
    cfg = ExperimentConfig(family="classic")
    with pytest.raises(ValidationError):
        cfg.family = "patchcore"
