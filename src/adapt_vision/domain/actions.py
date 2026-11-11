"""Eylem kataloğu sözleşmesi (needs §11.1, FR-10).

Katalog pilot bitiminde bütün yöntemler için dondurulur (`frozen_at`); SHA-256'sı ön kayda
yazılır. Bütünlük onarımları (bozuk dosya, sızıntı, şema) katalogda yer almaz; onlar tüm
yöntemler için ortak kapıdır (needs §11.1 'Kritik ayrım'). Eşik değişikliği de eylem değildir.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, model_validator

from adapt_vision.domain.base import DomainModel, Identifier, UtcDatetime
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.resources import BUDGET_KEYS
from adapt_vision.domain.vision import ModelFamily

_SECTIONS = ("model", "preprocess")


class ActionSpec(DomainModel):
    id: Identifier
    family: ActionFamily
    description: str = Field(min_length=1)
    model_family: ModelFamily | None = None
    changes: dict[str, Any] = Field(default_factory=dict)
    expensive: bool  # yeni fit gerektirir (needs §11.2 "pahalı fit")
    upper_cost: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _consistent(self) -> ActionSpec:
        unknown = sorted(set(self.upper_cost) - set(BUDGET_KEYS))
        if unknown:
            raise ValueError(f"bilinmeyen bütçe anahtarı: {unknown}")
        if any(v < 0 for v in self.upper_cost.values()):
            raise ValueError("maliyet üst tahmini negatif olamaz")
        configures = self.family in (ActionFamily.DATA, ActionFamily.MODEL)
        if not configures and self.changes:
            raise ValueError("analiz/stop eylemi yapılandırma değiştirmez")
        if self.family is ActionFamily.STOP and self.expensive:
            raise ValueError("stop eylemi pahalı olamaz")
        if configures and not self.changes:
            raise ValueError("veri/model eylemi en az bir değişiklik içermeli")
        if self.family is ActionFamily.MODEL and self.model_family is None:
            raise ValueError("model eylemi bir model ailesine bağlı olmalı")
        bad = [k for k in self.changes if "." not in k or k.split(".", 1)[0] not in _SECTIONS]
        if bad:
            raise ValueError(f"değişiklik anahtarı 'model.<alan>' veya 'preprocess.<alan>' "
                             f"olmalı: {bad}")
        return self


class ActionCatalog(DomainModel):
    version: str = Field(min_length=1)
    actions: tuple[ActionSpec, ...] = Field(min_length=1)
    frozen_at: UtcDatetime | None = None
    pilot_ref: str | None = None

    @model_validator(mode="after")
    def _unique_and_single_stop(self) -> ActionCatalog:
        ids = [a.id for a in self.actions]
        if len(set(ids)) != len(ids):
            raise ValueError("eylem kimlikleri benzersiz olmalı")
        if sum(a.family is ActionFamily.STOP for a in self.actions) != 1:
            raise ValueError("katalogda tam olarak bir stop eylemi olmalı")
        return self

    def get(self, action_id: str) -> ActionSpec:
        for action in self.actions:
            if action.id == action_id:
                return action
        raise KeyError(action_id)
