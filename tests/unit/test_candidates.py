import pytest

pytest.importorskip("anomalib")

from adapt_vision.execution.catalog import initial_config  # noqa: E402
from adapt_vision.policies.candidates import (  # noqa: E402
    compose,
    configurable,
    neighbors,
    ordered,
    with_action,
)
from tests.fixtures.experiments import CATALOG  # noqa: E402

PC = initial_config("patchcore")


def test_neighbors_add_one_action_and_skip_evaluated():
    """DEC-004 §3: aday = incumbent + tek D/M eylemi; değerlendirilmiş yapılandırma aday değil."""
    first = neighbors(PC, (), CATALOG, {PC.key()})
    assert [c.action for c in first] == [a.id for a in configurable(CATALOG, "patchcore")]
    assert all(c.action_ids == (c.action,) for c in first)
    gain = compose(PC, ("d_illum_gain",), CATALOG)
    later = neighbors(PC, ("d_illum_gain",), CATALOG, {PC.key(), gain.key()})
    assert "d_illum_gain" not in {c.action for c in later}
    flat = next(c for c in later if c.action == "d_illum_flatfield")
    assert flat.action_ids == ("d_illum_flatfield",)  # aynı anahtar: eski eylem yer değiştirir
    assert flat.config.preprocess.illumination == "flatfield"
    seen = neighbors(PC, ("d_illum_gain",), CATALOG, {PC.key(), gain.key(), flat.config.key()})
    assert "d_illum_flatfield" not in {c.action for c in seen}


def test_with_action_keeps_catalog_order_and_compose_rejects_conflicts():
    assert with_action(("m_pc_coreset_025",), "d_illum_gain", CATALOG) == (
        "d_illum_gain", "m_pc_coreset_025")
    assert ordered(("m_pc_neighbors_3", "d_illum_gain"), CATALOG) == (
        "d_illum_gain", "m_pc_neighbors_3")
    with pytest.raises(ValueError):
        compose(PC, ("m_pc_coreset_001", "m_pc_coreset_025"), CATALOG)
    assert compose(PC, (), CATALOG) == PC


def test_family_specific_actions_are_excluded():
    classic = neighbors(initial_config("classic"), (), CATALOG, set())
    assert {c.action for c in classic} == {"d_illum_gain", "d_illum_flatfield",
                                           "d_aug_photometric", "d_resize_320"}
