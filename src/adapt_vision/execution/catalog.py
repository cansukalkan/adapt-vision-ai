"""Eylem kataloğu v1 ve eylemlerin deney yapılandırmasına uygulanması (needs §11.1, FR-10).

Katalog içeriği sonuç görülmeden yazılır. Pilot yalnız maliyet üst tahminlerini doldurur
(`with_upper_costs`) ve katalog `freeze` ile dondurulur (DEC-003). Model yapılandırmaları sözlük
olarak tutulur; `adapter_config` bunları ilgili adapter config'ine doğrular (vision extra'sı
gerektiğinde tembel olarak içe aktarılır).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from adapt_vision.data.preprocess import PreprocessConfig
from adapt_vision.domain.actions import ActionCatalog, ActionSpec
from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.storage.hashing import sha256_json

CATALOG_VERSION = "actions_v2"  # DEC-006: yerel CPU, PatchCore-%1 başlangıcı
EAD_BASE_STEPS = 10_000  # ADR-010; pilot adım eğrisine göre DEC-003'te dondurulur


class ExperimentConfig(DomainModel):
    family: ModelFamily
    model: dict[str, Any] = Field(default_factory=dict)  # adapter config alanları (farklar)
    preprocess: PreprocessConfig = Field(default_factory=PreprocessConfig)

    def key(self) -> str:
        """Cache anahtarının yapılandırma parçası (needs §11.4)."""
        return sha256_json(self.model_dump(mode="json"))


_INITIAL_MODEL: dict[str, dict[str, Any]] = {
    # DEC-006: PatchCore-%1 (Roth vd., CVPR 2022). %10'a göre ~5 kat hızlı, doğruluk farkı küçük.
    "patchcore": {"coreset_ratio": 0.01},
    "efficientad": {"train_steps": EAD_BASE_STEPS},
    "classic": {},
}


def initial_config(family: ModelFamily) -> ExperimentConfig:
    """E0 başlangıç adayı: adaptasyon yok (needs §12.1)."""
    return ExperimentConfig(family=family, model=dict(_INITIAL_MODEL[family]))


def adapter_config(config: ExperimentConfig) -> BaseModel:
    if config.family == "patchcore":
        from adapt_vision.vision.patchcore import PatchCoreConfig

        return PatchCoreConfig.model_validate(config.model)
    if config.family == "efficientad":
        from adapt_vision.vision.efficientad import EfficientAdConfig

        return EfficientAdConfig.model_validate(config.model)
    from adapt_vision.vision.classic import ClassicConfig

    return ClassicConfig.model_validate(config.model)


def build_catalog() -> ActionCatalog:
    d, m, a = ActionFamily.DATA, ActionFamily.MODEL, ActionFamily.ANALYSIS
    actions = (
        ActionSpec(id="d_illum_gain", family=d, expensive=True,
                   description="Görüntü başına küresel parlaklık normalizasyonu (train + çıkarım)",
                   changes={"preprocess.illumination": "gain_normalize"}),
        ActionSpec(id="d_illum_flatfield", family=d, expensive=True,
                   description="Düşük frekanslı aydınlatma alanı düzeltmesi (flat-field)",
                   changes={"preprocess.illumination": "flatfield"}),
        ActionSpec(id="d_aug_photometric", family=d, expensive=True,
                   description="Train'e fotometrik augmentasyon kopyası "
                               "(kazanç 0,8–1,2, hafif blur)",
                   changes={"preprocess.augmentation": "photometric"}),
        ActionSpec(id="d_resize_320", family=d, expensive=True,
                   description="Giriş çözünürlüğü 320 px (resize/pad seçimi)",
                   changes={"model.image_size": 320}),
        ActionSpec(id="m_pc_coreset_005", family=m, model_family="patchcore", expensive=True,
                   description="PatchCore coreset oranı 0,05",
                   changes={"model.coreset_ratio": 0.05}),
        ActionSpec(id="m_pc_coreset_010", family=m, model_family="patchcore", expensive=True,
                   description="PatchCore coreset oranı 0,10 (makale varsayılanı)",
                   changes={"model.coreset_ratio": 0.10}),
        ActionSpec(id="m_pc_neighbors_3", family=m, model_family="patchcore", expensive=True,
                   description="PatchCore komşu sayısı 3", changes={"model.num_neighbors": 3}),
        ActionSpec(id="m_ead_medium", family=m, model_family="efficientad", expensive=True,
                   description="EfficientAD orta boy (M) ağ",
                   changes={"model.model_size": "medium"}),
        ActionSpec(id="m_ead_steps_long", family=m, model_family="efficientad", expensive=True,
                   description="EfficientAD eğitim adımı ×2",
                   changes={"model.train_steps": 2 * EAD_BASE_STEPS}),
        ActionSpec(id="a_quality_profile", family=a, expensive=False,
                   description="Train ve dev_search kalite profili + drift özeti"),
        ActionSpec(id="a_error_subgroups", family=a, expensive=False,
                   description="Kusur türü ve kalite alt grubu bazında FP/FN profili"),
        ActionSpec(id="stop", family=ActionFamily.STOP, expensive=False,
                   description="Uygun aday yok veya fayda/maliyet koşulu sağlanmıyor"),
    )
    return ActionCatalog(version=CATALOG_VERSION, actions=actions)


def applicable(action: ActionSpec, family: ModelFamily) -> bool:
    return (action.family in (ActionFamily.DATA, ActionFamily.MODEL)
            and action.model_family in (None, family))


def apply_action(config: ExperimentConfig, action: ActionSpec) -> ExperimentConfig:
    if not applicable(action, config.family):
        raise ValueError(f"{action.id} eylemi {config.family} yapılandırmasına uygulanamaz")
    model = dict(config.model)
    prep = config.preprocess.model_dump(exclude={"schema_version"})
    for key, value in action.changes.items():
        section, field = key.split(".", 1)
        (model if section == "model" else prep)[field] = value
    updated = ExperimentConfig(family=config.family, model=model,
                               preprocess=PreprocessConfig.model_validate(prep))
    adapter_config(updated)  # geçersiz alan/değer burada ValidationError verir
    return updated


def with_upper_costs(
    catalog: ActionCatalog, costs: Mapping[str, Mapping[str, float]], *, safety: float = 1.5
) -> ActionCatalog:
    """Pilot ölçümünü güvenlik payıyla üst tahmine çevirir (needs §11.3)."""
    if safety < 1.0:
        raise ValueError("güvenlik payı en az 1 olmalı")
    actions = []
    for action in catalog.actions:
        data = action.model_dump()
        if action.id in costs:
            data["upper_cost"] = {k: float(v) * safety for k, v in costs[action.id].items()}
        actions.append(ActionSpec.model_validate(data))
    return ActionCatalog.model_validate({**catalog.model_dump(), "actions": actions})


def freeze(catalog: ActionCatalog, *, now: datetime, pilot_ref: str) -> ActionCatalog:
    if catalog.frozen_at is not None:
        raise ValueError("katalog zaten dondurulmuş")
    missing = [a.id for a in catalog.actions if a.expensive and not a.upper_cost]
    if missing:
        raise ValueError(f"maliyet üst tahmini eksik: {missing}")
    return ActionCatalog.model_validate({**catalog.model_dump(), "frozen_at": now,
                                         "pilot_ref": pilot_ref})


def catalog_sha256(catalog: ActionCatalog) -> str:
    return sha256_json(catalog.model_dump(mode="json"))


def pilot_plan_keys(catalog: ActionCatalog, family: ModelFamily) -> list[tuple[str, str]]:
    """Pilot satırı → yapılandırma anahtarı (başlangıç + her uygulanabilir pahalı eylem)."""
    base = initial_config(family)
    return [("baseline", base.key())] + [
        (a.id, apply_action(base, a).key()) for a in catalog.actions
        if a.expensive and applicable(a, family)]
