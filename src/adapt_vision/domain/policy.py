"""Politika koşusu sözleşmeleri (needs §11.2–11.4, §12.1, §16.1 ExperimentSpec/Run; DEC-004).

Bir politika koşusu politika × kategori × hedef × seed birimidir (DEC-003 §2). Bütçe yalnız
sınırlı kaynakları içerir; maliyet vektörleri `BUDGET_KEYS` anahtarlarıyla tutulur ve kaynaklar
birbirine çevrilmez (needs §11.2).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, PositiveInt, model_validator

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.resources import BUDGET_KEYS
from adapt_vision.domain.vision import ModelFamily

Target = Literal["clean", "lighting", "blur", "resolution"]
PolicyId = Literal["e0", "e1", "e2", "b0", "b1", "b2", "b3", "b4", "b5", "b6"]
StopReason = Literal["policy_stop", "max_fits", "patience", "no_feasible_action",
                     "budget_exhausted"]
StepStatus = Literal["accepted", "rejected", "invalid", "failed", "analysis"]
SignalStatus = Literal["drift", "no_drift", "insufficient_samples", "not_applicable"]


def check_vector(vector: dict[str, float], *, positive: bool) -> None:
    unknown = sorted(set(vector) - set(BUDGET_KEYS))
    if unknown:
        raise ValueError(f"bilinmeyen bütçe anahtarı: {unknown}")
    if any(v < 0 or (positive and v == 0) for v in vector.values()):
        raise ValueError("bütçe pozitif, maliyet negatif olmayan olmalı")


class Tolerances(DomainModel):
    """DEC-003 §5 kabul ve durma toleransları."""

    min_gain: float = Field(default=0.005, ge=0)
    clean_regression: float = Field(default=0.01, ge=0)
    aupro_drop: float = Field(default=0.02, ge=0)
    patience: PositiveInt = 3


class PolicyRunSpec(DomainModel):
    policy_id: PolicyId
    family: ModelFamily
    category: Identifier
    target: Target
    seed: int = Field(ge=0)
    catalog_sha256: Sha256
    budget: dict[str, float] = Field(min_length=1)
    max_fits: PositiveInt = 8
    tolerances: Tolerances = Field(default_factory=Tolerances)

    @model_validator(mode="after")
    def _budget(self) -> PolicyRunSpec:
        check_vector(self.budget, positive=True)
        return self


class QualitySignal(DomainModel):
    """DEC-004 §1: hedef koşul ↔ aynı dev_search görüntülerinin temiz hâli (göreli drift)."""

    target: Target
    status: SignalStatus
    drifted_features: tuple[str, ...] = ()
    per_condition: dict[str, SignalStatus] = Field(default_factory=dict)
    n_images: int = Field(ge=0)


class StepRecord(DomainModel):
    step: PositiveInt
    kind: Literal["fit", "analysis"]
    action_ids: tuple[Identifier, ...] = Field(min_length=1)
    config_key: Sha256 | None = None
    status: StepStatus
    q_target: float | None = None
    clean_auroc: float | None = None
    aupro: float | None = None
    cost: dict[str, float]
    cache_hit: bool = False
    rationale: str
    incumbent_q: float
    spent_after: dict[str, float]

    @model_validator(mode="after")
    def _vectors(self) -> StepRecord:
        check_vector(self.cost, positive=False)
        check_vector(self.spent_after, positive=False)
        return self


class PolicyRunResult(DomainModel):
    run_id: Identifier
    spec: PolicyRunSpec
    started_at: UtcDatetime
    finished_at: UtcDatetime
    initial_config_key: Sha256
    initial_q: float
    initial_clean_auroc: float
    initial_aupro: float | None
    incumbent_action_ids: tuple[Identifier, ...]
    incumbent_config_key: Sha256
    incumbent_q: float
    steps: tuple[StepRecord, ...]
    spent: dict[str, float]
    n_fits: int = Field(ge=0)
    stop_reason: StopReason
