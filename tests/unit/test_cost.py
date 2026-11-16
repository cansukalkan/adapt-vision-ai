from adapt_vision.experiments.cost import CostModel, feature_keys
from adapt_vision.experiments.evaluate import ModelConfig

BASE = ModelConfig()
BANK = [f"b{i}" for i in range(90)]
REF = [f"r{i}" for i in range(10)]
DEV = [f"d{i}" for i in range(54)]
MODEL = CostModel({"224|": 0.05, "320|": 0.1, "224|illum_norm": 0.07, "320|illum_norm": 0.12},
                  {"5000|1": 1.0, "5000|3": 1.5, "10000|1": 2.0, "10000|3": 3.0})


def _cost(candidate, variant=None):
    return MODEL.nominal(candidate, BASE, variant, BANK, REF, DEV)


def test_baseline_needs_no_new_pass_and_pays_only_for_search():
    cost = _cost(BASE)
    assert cost["new_passes"] == 0 and cost["nominal_seconds"] == 1.0


def test_actions_that_reuse_baseline_features_are_cheap():
    assert _cost(BASE.with_changes({"max_patches": 10000}))["new_passes"] == 0
    assert _cost(BASE.with_changes({"k": 3}))["nominal_seconds"] == 1.5


def test_new_resolution_re_encodes_every_image_once_per_variant():
    clean = _cost(BASE.with_changes({"input_size": 320}))
    assert clean["new_passes"] == 90 + 10 + 54
    degraded = _cost(BASE.with_changes({"input_size": 320}), "blur_s1")
    assert degraded["new_passes"] == 90 + 10 + 54 * 2  # temiz + bozulmuş geliştirme görüntüleri
    assert degraded["measurements"] == 2


def test_bank_augmentation_only_adds_bank_variants():
    cost = _cost(BASE.with_changes({"bank_augment": "brightness"}))
    assert cost["new_passes"] == 90 * 2


def test_cost_does_not_depend_on_what_other_campaigns_did():
    first = _cost(BASE.with_changes({"data_transform": "illum_norm"}), "illumination_s1")
    again = _cost(BASE.with_changes({"data_transform": "illum_norm"}), "illumination_s1")
    assert first == again and first["new_passes"] == 90 + 10 + 54 * 2


def test_feature_keys_distinguish_encoder_versions():
    a = feature_keys(BASE, None, BANK, REF, DEV)
    b = feature_keys(BASE.with_changes({"feature_layer": 7}), None, BANK, REF, DEV)
    assert not (a & b)
