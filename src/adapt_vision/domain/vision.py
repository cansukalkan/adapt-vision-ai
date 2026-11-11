"""Görsel model sürümü ve tahmin sözleşmeleri (needs §16.1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import model_validator

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.enums import TopLabel

ModelFamily = Literal["patchcore", "efficientad", "classic"]


class ModelVersion(DomainModel):
    id: Identifier
    run_id: Identifier
    family: ModelFamily
    weights_uri: str | None
    weights_sha256: Sha256 | None
    preprocessing: dict[str, Any]
    threshold: float | None = None
    threshold_source: Literal["dev_search", "dev_confirm"] | None = None
    created_at: UtcDatetime

    @model_validator(mode="after")
    def _threshold_has_source(self) -> ModelVersion:
        if (self.threshold is None) != (self.threshold_source is None):
            raise ValueError(
                "threshold ve threshold_source birlikte verilmeli (eşik testte aranmaz)"
            )
        return self


class Prediction(DomainModel):
    id: Identifier
    case_id: Identifier | None = None
    asset_id: Identifier
    model_id: Identifier
    score: float  # anomali skoru; olasılık değildir (needs §2.1)
    map_uri: str | None
    predicted_label: TopLabel | None = None
    abstention: bool = False
    abstention_reason: str | None = None

    @model_validator(mode="after")
    def _abstention_reason(self) -> Prediction:
        if self.abstention and not self.abstention_reason:
            raise ValueError("abstention=true için abstention_reason zorunlu")
        return self
