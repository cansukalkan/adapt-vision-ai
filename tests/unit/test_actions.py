import pytest
from pydantic import ValidationError

from adapt_vision.domain.actions import ActionCatalog, ActionSpec
from adapt_vision.domain.enums import ActionFamily

STOP = ActionSpec(id="stop", family=ActionFamily.STOP, description="dur", expensive=False)


def _m(**kw):
    base = {"id": "m1", "family": ActionFamily.MODEL, "description": "x",
            "model_family": "patchcore", "changes": {"model.coreset_ratio": 0.01},
            "expensive": True}
    return ActionSpec(**{**base, **kw})


def test_action_spec_enforces_family_rules():
    """needs §11.1: D/M yapılandırma değiştirir; A/Stop değiştirmez; M bir aileye bağlıdır."""
    assert _m().model_family == "patchcore"
    with pytest.raises(ValidationError, match="ailesine"):
        _m(model_family=None)
    with pytest.raises(ValidationError, match="değişiklik"):
        _m(changes={})
    with pytest.raises(ValidationError, match="model.<alan>"):
        _m(changes={"coreset_ratio": 0.01})
    with pytest.raises(ValidationError, match="değiştirmez"):
        ActionSpec(id="a", family=ActionFamily.ANALYSIS, description="x", expensive=False,
                   changes={"model.x": 1})
    with pytest.raises(ValidationError, match="pahalı"):
        ActionSpec(id="s", family=ActionFamily.STOP, description="x", expensive=True)


def test_upper_cost_uses_budget_keys():
    """needs §11.2: maliyet üst tahmini bütçe vektörü anahtarlarıyla."""
    assert _m(upper_cost={"gpu_seconds": 10.0}).upper_cost == {"gpu_seconds": 10.0}
    with pytest.raises(ValidationError, match="bütçe anahtarı"):
        _m(upper_cost={"dollars": 1.0})
    with pytest.raises(ValidationError, match="negatif"):
        _m(upper_cost={"gpu_seconds": -1.0})


def test_catalog_requires_unique_ids_and_single_stop():
    cat = ActionCatalog(version="v", actions=(_m(), STOP))
    assert cat.get("m1").id == "m1"
    with pytest.raises(KeyError):
        cat.get("yok")
    with pytest.raises(ValidationError, match="benzersiz"):
        ActionCatalog(version="v", actions=(_m(), _m(), STOP))
    with pytest.raises(ValidationError, match="stop"):
        ActionCatalog(version="v", actions=(_m(),))
