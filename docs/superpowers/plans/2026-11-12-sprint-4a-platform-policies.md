# Sprint 4A — Deney Platformu ve Baseline Politikaları Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ajanlardan bağımsız bir deney platformu kurmak. Bütçe defteri, ortak deney önbelleği, zaman aşımı ve yeniden oynatma ile E0, E1, E2, B0, B1, B2 (TPE) ve B6 (kural) politikaları aynı dondurulmuş katalog ve aynı kurallarla koşar.

**Architecture:** Katmanlar:
- `domain/policy.py`: sözleşmeler.
- `execution/`: `budget.py` bütçe defteri; `evaluator.py` önbellek, üst maliyet, süreç izolasyonu; `quality_signal.py` göreli drift.
- `policies/`:
  - `objective.py`: Q ve kabul kapısı;
  - `candidates.py`: aday kuralı;
  - `base.py`: politika arayüzü;
  - `fixed.py`, `random_search.py`, `tpe.py`, `rule.py`: politikalar;
  - `runner.py`: needs §11.4 döngüsü;
  - `registry.py`: kimlik → politika.

Döngü bütün politikalar için aynıdır; politika yalnız seçer. Bağımlılık yönü spec §2 ile uyumludur: `interfaces → policies → execution → data/analysis/vision → storage → domain`.

**Tech Stack:** Python 3.12, Pydantic 2, pandas, scipy, Optuna (yeni; TPE), multiprocessing (spawn), pytest, ruff (satır ≤ 100).

**Spec:**
- [`docs/superpowers/specs/2026-11-10-adapt-vision-design.md`](../specs/2026-11-10-adapt-vision-design.md)
- Kararlar: [`DEC-003`](../../decisions/DEC-003-catalog-budget-tolerances.md), [`DEC-004`](../../decisions/DEC-004-policy-run-protocol.md)
- Gereksinimler: `needs.md` §11.1–11.4, §12.1

## Global Constraints

- Her komuttan önce: `export UV_PROJECT_ENVIRONMENT="C:/Users/cansu/.venvs/adapt-vision" VIRTUAL_ENV=`.
- Domain modelleri `DomainModel` tabanlıdır (`frozen=True`, `extra="forbid"`); şema değişirse `uv run python scripts/export_schemas.py` (DoD 4).
- Bütçe anahtarları yalnız `BUDGET_KEYS` (needs §11.2). Kaynaklar birbirine çevrilip toplanmaz.
- Yalnız `dev_search` kullanılır; `dev_confirm` ve final test okunmaz; görülmemiş şiddet (3) kullanılmaz.
- Toleranslar DEC-003 §5'tir: 0,005 / 0,01 / 0,02 / 3. Bütçe 2 GPU-saat ve 8 fit'tir (politika × kategori × hedef × seed başına).
- E0 değerlendirmesi ortaktır ve politika bütçesine yazılmaz (DEC-004 §3).
- Önbellekten gelen sonuç orijinal maliyetiyle yazılır (needs §11.4).
- Kod blokları `<!-- file: yol -->` işaretinin ardından dosyanın **tam** içeriğidir.
- ruff satır uzunluğu 100; yorum ve docstring'ler Türkçe; gereksinim/karar kimliği test docstring'inde anılır (DoD 3).

## File Structure

| Dosya | Sorumluluk |
|---|---|
| `src/adapt_vision/domain/policy.py` | `Tolerances`, `PolicyRunSpec`, `QualitySignal`, `StepRecord`, `PolicyRunResult` |
| `src/adapt_vision/execution/budget.py` | `BudgetLedger`, `Reservation` |
| `src/adapt_vision/execution/quality_signal.py` | `combine`, `quality_signal` (göreli drift) |
| `src/adapt_vision/execution/evaluator.py` | `upper_cost`, `timeout_seconds`, `Evaluation`, `CachedEvaluator`, `run_isolated` |
| `src/adapt_vision/policies/objective.py` | `target_conditions`, `Outcome`, `outcome`, `accepts` |
| `src/adapt_vision/policies/candidates.py` | `Candidate`, `configurable`, `ordered`, `with_action`, `compose`, `neighbors` |
| `src/adapt_vision/policies/base.py` | `Proposal`, `PolicyState`, `SelectionPolicy` |
| `src/adapt_vision/policies/fixed.py` | `E1_ORDER`, `B0_ORDER`, `NoAdaptation`, `FixedOrder`, `next_in_order` |
| `src/adapt_vision/policies/random_search.py` | `RandomSearch` (B1) |
| `src/adapt_vision/policies/tpe.py` | `search_space`, `TpeSearch` (B2, E2) |
| `src/adapt_vision/policies/rule.py` | `rule_order`, `RuleBased` (B6) |
| `src/adapt_vision/policies/runner.py` | `policy_run_id`, `run_policy` |
| `src/adapt_vision/policies/registry.py` | `POLICY_IDS`, `build_policy` |
| `src/adapt_vision/interfaces/cli.py` | `policy-run` komutu |
| `tests/fixtures/experiments.py` | Dondurulmuş katalog, sahte deney fonksiyonları |

---

### Task 1: Politika koşusu sözleşmeleri

**Files:**
- Create: `src/adapt_vision/domain/policy.py`
- Modify: `src/adapt_vision/contracts.py` (EXPORTED_MODELS'e 3 model)
- Create: `schemas/policy_run_spec.schema.json`, `schemas/policy_run_result.schema.json`, `schemas/quality_signal.schema.json` (betikle)
- Test: `tests/unit/test_policy_contracts.py`

**Interfaces:**
- Produces:
  - `Target = Literal["clean","lighting","blur","resolution"]`
  - `PolicyId = Literal["e0","e1","e2","b0","b1","b2","b6"]`
  - `StopReason`, `StepStatus`, `SignalStatus`
  - `Tolerances(min_gain, clean_regression, aupro_drop, patience)`
  - `PolicyRunSpec(policy_id, family, category, target, seed, catalog_sha256, budget, max_fits=8, tolerances)`
  - `QualitySignal(target, status, drifted_features, per_condition, n_images)`
  - `StepRecord(step, kind, action_ids, config_key, status, q_target, clean_auroc, aupro, cost, cache_hit, rationale, incumbent_q, spent_after)`
  - `PolicyRunResult(...)`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_policy_contracts.py -->
```python
import pytest
from pydantic import ValidationError

from adapt_vision.domain.policy import PolicyRunSpec, QualitySignal, StepRecord, Tolerances

SHA = "a" * 64


def _spec(**kw):
    base = {"policy_id": "b1", "family": "patchcore", "category": "capsule",
            "target": "lighting", "seed": 0, "catalog_sha256": SHA,
            "budget": {"gpu_seconds": 7200.0}}
    return PolicyRunSpec(**{**base, **kw})


def test_spec_defaults_follow_dec003():
    """DEC-003 §2/§5: 8 fit; toleranslar 0,005 / 0,01 / 0,02 / 3."""
    s = _spec()
    assert s.max_fits == 8
    assert s.tolerances == Tolerances(min_gain=0.005, clean_regression=0.01, aupro_drop=0.02,
                                      patience=3)


@pytest.mark.parametrize("budget", [{}, {"gpu_hours": 1.0}, {"gpu_seconds": 0.0},
                                    {"gpu_seconds": -1.0}])
def test_spec_rejects_invalid_budget(budget):
    """needs §11.2: bütçe yalnız bilinen kaynaklarda ve pozitif."""
    with pytest.raises(ValidationError):
        _spec(budget=budget)


def test_spec_rejects_unknown_policy_and_target():
    with pytest.raises(ValidationError):
        _spec(policy_id="b5")
    with pytest.raises(ValidationError):
        _spec(target="noise")


def test_step_record_requires_known_cost_keys_and_an_action():
    ok = {"step": 1, "kind": "fit", "action_ids": ("d_illum_gain",), "config_key": SHA,
          "status": "accepted", "cost": {"gpu_seconds": 10.0}, "rationale": "r",
          "incumbent_q": 0.9, "spent_after": {"gpu_seconds": 10.0}}
    StepRecord(**ok)
    with pytest.raises(ValidationError):
        StepRecord(**{**ok, "cost": {"tokens": 1.0}})
    with pytest.raises(ValidationError):
        StepRecord(**{**ok, "action_ids": ()})


def test_quality_signal_statuses():
    """DEC-004 §1: göreli drift durumları."""
    QualitySignal(target="clean", status="not_applicable", n_images=53)
    with pytest.raises(ValidationError):
        QualitySignal(target="blur", status="maybe", n_images=1)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_policy_contracts.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.domain.policy`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/domain/policy.py -->
```python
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
PolicyId = Literal["e0", "e1", "e2", "b0", "b1", "b2", "b6"]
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
```

`src/adapt_vision/contracts.py` içinde import ve kayıt ekle:

```python
from adapt_vision.domain.policy import PolicyRunResult, PolicyRunSpec, QualitySignal
...
    "action_catalog": ActionCatalog,
    "policy_run_spec": PolicyRunSpec,
    "policy_run_result": PolicyRunResult,
    "quality_signal": QualitySignal,
}
```

- [ ] **Step 4: Run tests, export schemas**

Run: `uv run pytest tests/unit/test_policy_contracts.py -q && uv run python scripts/export_schemas.py && uv run pytest tests/contracts -q`
Expected: PASS; üç yeni `schemas/*.schema.json`.

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/domain/policy.py src/adapt_vision/contracts.py schemas tests/unit/test_policy_contracts.py
git commit -m "feat(domain): politika koşusu sözleşmeleri (PB-25, DEC-004)"
```

---

### Task 2: Bütçe defteri

**Files:**
- Create: `src/adapt_vision/execution/budget.py`
- Test: `tests/unit/test_budget.py`

**Interfaces:**
- Produces:
  - `BudgetLedger(limits)` ve özellikleri: `.limits`, `.spent`, `.reserved`, `.fits(cost) -> bool`, `.reserve(cost) -> Reservation`, `.settle(reservation, actual)`, `.remaining() -> dict`.
  - Bütçe aşımında `AdaptError(BUDGET_EXCEEDED)`.

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_budget.py -->
```python
import pytest

from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.execution.budget import BudgetLedger


def test_reserve_and_settle_respect_vector_limit():
    """needs §11.2: spent + reserved + aday ≤ B; sınırsız kaynaklar yalnız kaydedilir."""
    ledger = BudgetLedger({"gpu_seconds": 100.0})
    r = ledger.reserve({"gpu_seconds": 60.0, "cpu_seconds": 500.0})
    assert not ledger.fits({"gpu_seconds": 41.0}) and ledger.fits({"gpu_seconds": 40.0})
    ledger.settle(r, {"gpu_seconds": 30.0, "cpu_seconds": 25.0})
    assert ledger.spent["gpu_seconds"] == 30.0 and ledger.spent["cpu_seconds"] == 25.0
    assert ledger.remaining() == {"gpu_seconds": 70.0}


def test_over_budget_reservation_is_structured_error():
    """needs §17: BUDGET_EXCEEDED yapılandırılmış hata kodu."""
    ledger = BudgetLedger({"gpu_seconds": 10.0})
    with pytest.raises(AdaptError) as err:
        ledger.reserve({"gpu_seconds": 11.0})
    assert err.value.code is ErrorCode.BUDGET_EXCEEDED


def test_overshoot_is_recorded_and_blocks_later_reservations():
    """needs §11.4: gerçek maliyet rezervi aşabilir; aşım harcamada görünür."""
    ledger = BudgetLedger({"wall_seconds": 10.0})
    r = ledger.reserve({"wall_seconds": 5.0})
    ledger.settle(r, {"wall_seconds": 12.0})
    assert ledger.remaining()["wall_seconds"] == -2.0 and not ledger.fits({})


def test_settle_twice_and_bad_vectors_fail():
    ledger = BudgetLedger({"gpu_seconds": 10.0})
    r = ledger.reserve({"gpu_seconds": 1.0})
    ledger.settle(r, {})
    with pytest.raises(ValueError):
        ledger.settle(r, {})
    for bad in ({}, {"gpu_hours": 1.0}, {"gpu_seconds": 0.0}):
        with pytest.raises(ValueError):
            BudgetLedger(bad)
    with pytest.raises(ValueError):
        ledger.reserve({"gpu_seconds": -1.0})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_budget.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.execution.budget`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/execution/budget.py -->
```python
"""Bütçe defteri: rezerv ve uzlaştırma (needs §11.2, §11.4; DEC-003 §2, DEC-004 §3).

Her sınırlı kaynak k için `spent[k] + reserved[k] + aday[k] ≤ B[k]` sağlanmadan rezerv verilmez.
Sınırı olmayan kaynaklar yalnız kaydedilir. Gerçek maliyet rezervi aşabilir (ör. önbellekteki eski
ölçüm); aşım `spent` içinde görünür ve sonraki rezervleri engeller.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from dataclasses import dataclass

from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.domain.resources import BUDGET_KEYS

_EPS = 1e-9


@dataclass(frozen=True)
class Reservation:
    id: int
    cost: dict[str, float]


def _vector(cost: Mapping[str, float]) -> dict[str, float]:
    unknown = sorted(set(cost) - set(BUDGET_KEYS))
    if unknown:
        raise ValueError(f"bilinmeyen bütçe anahtarı: {unknown}")
    if any(v < 0 for v in cost.values()):
        raise ValueError("maliyet negatif olamaz")
    return {k: float(v) for k, v in cost.items()}


class BudgetLedger:
    def __init__(self, limits: Mapping[str, float]) -> None:
        if not limits or set(limits) - set(BUDGET_KEYS):
            raise ValueError(f"geçersiz bütçe: {dict(limits)}")
        if any(v <= 0 for v in limits.values()):
            raise ValueError("bütçe sınırları pozitif olmalı")
        self.limits = {k: float(v) for k, v in limits.items()}
        self.spent = dict.fromkeys(BUDGET_KEYS, 0.0)
        self._open: dict[int, Reservation] = {}
        self._ids = itertools.count(1)

    @property
    def reserved(self) -> dict[str, float]:
        total = dict.fromkeys(BUDGET_KEYS, 0.0)
        for r in self._open.values():
            for k, v in r.cost.items():
                total[k] += v
        return total

    def fits(self, cost: Mapping[str, float]) -> bool:
        reserved = self.reserved
        return all(self.spent[k] + reserved[k] + float(cost.get(k, 0.0)) <= limit + _EPS
                   for k, limit in self.limits.items())

    def reserve(self, cost: Mapping[str, float]) -> Reservation:
        clean = _vector(cost)
        if not self.fits(clean):
            raise AdaptError(ErrorCode.BUDGET_EXCEEDED, "rezerv bütçeyi aşar",
                             {"cost": clean, "spent": dict(self.spent), "limits": self.limits})
        r = Reservation(next(self._ids), clean)
        self._open[r.id] = r
        return r

    def settle(self, reservation: Reservation, actual: Mapping[str, float]) -> None:
        if self._open.pop(reservation.id, None) is None:
            raise ValueError(f"rezerv {reservation.id} açık değil")
        for k, v in _vector(actual).items():
            self.spent[k] += v

    def remaining(self) -> dict[str, float]:
        reserved = self.reserved
        return {k: limit - self.spent[k] - reserved[k] for k, limit in self.limits.items()}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_budget.py -q`
Expected: PASS (4 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/execution/budget.py tests/unit/test_budget.py
git commit -m "feat(execution): vektör bütçe defteri, rezerv ve uzlaştırma (PB-24)"
```

---

### Task 3: Göreli kalite sinyali

**Files:**
- Create: `src/adapt_vision/execution/quality_signal.py`
- Test: `tests/unit/test_quality_signal.py`, `tests/integration/test_quality_signal.py`

**Interfaces:**
- Consumes:
  - `DriftReport`, `drift_summary`, `DriftConfig` (`analysis/drift.py`)
  - `quality_table` (`analysis/quality_profile.py`)
  - `dev_conditions`, `apply_corruption`
  - `QualitySignal` (Task 1)
- Produces:
  - `combine(target, reports: dict[str, DriftReport], n_images) -> QualitySignal`
  - `quality_signal(contents, *, category, target, config=None) -> QualitySignal`

- [ ] **Step 1: Write the failing tests**

<!-- file: tests/unit/test_quality_signal.py -->
```python
import pandas as pd

from adapt_vision.analysis.drift import DriftReport
from adapt_vision.execution.quality_signal import combine

FEATURES = ("blur_laplacian_var", "brightness_mean")


def _report(status, drifted=()):
    table = pd.DataFrame({"feature": list(FEATURES), "drifted": [f in drifted for f in FEATURES]})
    return DriftReport(status, 53, 53, table)


def test_combine_unions_drifted_features_across_severities():
    """DEC-004 §1: iki dev şiddeti ayrı sınanır; sinyal birleşimdir."""
    sig = combine("lighting", {"lighting_s1": _report("no_drift"),
                               "lighting_s2": _report("drift", ("brightness_mean",))}, 53)
    assert sig.status == "drift" and sig.drifted_features == ("brightness_mean",)
    assert sig.per_condition == {"lighting_s1": "no_drift", "lighting_s2": "drift"}
    assert sig.n_images == 53


def test_combine_insufficient_and_no_drift():
    mixed = {"blur_s1": _report("insufficient_samples"), "blur_s2": _report("no_drift")}
    assert combine("blur", mixed, 9).status == "insufficient_samples"
    assert combine("blur", {"blur_s1": _report("no_drift")}, 53).status == "no_drift"
```

<!-- file: tests/integration/test_quality_signal.py -->
```python
from adapt_vision.analysis.drift import DriftConfig
from adapt_vision.execution.quality_signal import quality_signal


def test_relative_signal_compares_dev_with_its_clean_self(contents):
    """DEC-004 §1: göreli drift yalnız dev_search kullanır; temiz hedefte uygulanmaz."""
    idx = contents.index
    n_dev = int(((idx.category == "bottle") & (idx.split == "dev_search")).sum())
    sig = quality_signal(contents, category="bottle", target="lighting")
    assert sig.n_images == n_dev and sig.status == "insufficient_samples"
    assert set(sig.per_condition) == {"lighting_s1", "lighting_s2"}
    loose = quality_signal(contents, category="bottle", target="lighting",
                           config=DriftConfig(min_samples=2))
    assert loose.status in ("drift", "no_drift")
    assert quality_signal(contents, category="bottle", target="clean").status == "not_applicable"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_quality_signal.py tests/integration/test_quality_signal.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.execution.quality_signal`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/execution/quality_signal.py -->
```python
"""Göreli kalite sinyali (DEC-004 §1; needs §11.1 A eylemi `a_quality_profile`).

Hedef koşulun dev_search görüntüleri, aynı görüntülerin temiz hâliyle karşılaştırılır. Mutlak
(train → dev) drift kusur bileşimini de yakaladığı için politikalara verilmez (S3 bulgusu). Aynı
görüntüler iki kez kullanıldığından örnekler eşleştirilmiştir; KS burada yalnız tarama amaçlıdır.
"""

from __future__ import annotations

from collections.abc import Mapping

from adapt_vision.analysis.drift import DriftConfig, DriftReport, drift_summary
from adapt_vision.analysis.quality_profile import quality_table
from adapt_vision.data.bundle import BundleContents
from adapt_vision.data.corruptions import apply_corruption, dev_conditions
from adapt_vision.data.quality import QUALITY_FEATURES
from adapt_vision.domain.enums import Split
from adapt_vision.domain.policy import QualitySignal, SignalStatus, Target
from adapt_vision.vision.base import load_rgb


def combine(target: Target, reports: Mapping[str, DriftReport], n_images: int) -> QualitySignal:
    statuses: dict[str, SignalStatus] = {name: r.status for name, r in reports.items()}
    features = sorted({f for r in reports.values() for f in r.drifted_features})
    status: SignalStatus = "no_drift"
    if "drift" in statuses.values():
        status = "drift"
    elif "insufficient_samples" in statuses.values():
        status = "insufficient_samples"
    return QualitySignal(target=target, status=status, drifted_features=tuple(features),
                         per_condition=statuses, n_images=n_images)


def quality_signal(
    contents: BundleContents, *, category: str, target: Target, config: DriftConfig | None = None
) -> QualitySignal:
    idx = contents.index
    dev = idx[(idx.category == category) & (idx.split == Split.DEV_SEARCH.value)]
    dev = dev.sort_values("asset_id")
    if dev.empty:
        raise ValueError(f"{category}: dev_search boş")
    if target == "clean":
        return QualitySignal(target="clean", status="not_applicable", n_images=len(dev))
    images = [load_rgb(contents.root / u) for u in dev.raw_uri]
    clean = quality_table(zip(dev.asset_id, images, strict=True))
    reports = {}
    for spec in dev_conditions():
        if spec.kind.value != target:
            continue
        corrupted = quality_table(
            zip(dev.asset_id, (apply_corruption(im, spec) for im in images), strict=True))
        reports[spec.name] = drift_summary(clean, corrupted, QUALITY_FEATURES,
                                           config or DriftConfig())
    return combine(target, reports, len(dev))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/unit/test_quality_signal.py tests/integration/test_quality_signal.py -q`
Expected: PASS (3 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/execution/quality_signal.py tests/unit/test_quality_signal.py tests/integration/test_quality_signal.py
git commit -m "feat(execution): göreli kalite sinyali (DEC-004 §1, S3 retro aksiyonu 1)"
```

---

### Task 4: Ortak önbellek, üst maliyet ve süreç izolasyonu

**Files:**
- Create: `src/adapt_vision/execution/evaluator.py`
- Create: `tests/fixtures/experiments.py`
- Test: `tests/unit/test_evaluator.py`

**Interfaces:**
- Consumes:
  - `experiment.run_experiment(contents, *, category, config, seed, out_dir, conditions, assets, embedder, n_bootstrap)`
  - `experiment._planned_device(config)`
  - `ResourceUsage.budget_vector()`
  - `ActionCatalog.get(id).upper_cost`
- Produces:
  - `upper_cost(action_ids, catalog) -> dict[str, float]`
  - `timeout_seconds(cost) -> float | None`
  - `Evaluation(metrics, cache_hit)` ve özellikleri: `.ok`, `.cost`
  - `CachedEvaluator(contents, *, category, seed, cache_root, conditions=(), assets=None, embedder=None, n_bootstrap=2000, isolate=False, experiment_fn=None)`; metotları: `.path_for(config)`, `__call__(config, *, timeout=None) -> Evaluation`
  - `run_isolated(fn, contents, config, out_dir, timeout, kwargs) -> dict`

- [ ] **Step 1: Write the fixture module and the failing test**

<!-- file: tests/fixtures/experiments.py -->
```python
"""Dondurulmuş katalog ve sahte deney fonksiyonları (politika ve evaluator testleri).

Fonksiyonlar modül düzeyindedir; spawn ile açılan alt süreç bunları içe aktarabilir.
"""

import time
from pathlib import Path

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.resources import ResourceUsage
from adapt_vision.storage.atomic import json_bytes

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ActionCatalog.model_validate_json(
    (ROOT / "configs" / "action_catalog_v1.json").read_text(encoding="utf-8"))


def fake_metrics(config, *, status="ok", wall=1.0, results=None):
    return {"status": status, "config_key": config.key(),
            "results": results or {"clean": {"image_auroc": 0.9, "aupro": 0.8}},
            "resources": ResourceUsage(device="cpu", cpu_seconds=wall, wall_seconds=wall,
                                       failed=status != "ok").model_dump(mode="json")}


def _write(out_dir: Path, metrics):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_bytes(json_bytes(metrics))
    return metrics


def fast_experiment(contents, *, config, out_dir, **kwargs):
    return _write(out_dir, fake_metrics(config))


def failing_experiment(contents, *, config, out_dir, **kwargs):
    _write(out_dir, fake_metrics(config, status="failed", wall=2.0))
    raise RuntimeError("model çöktü")


def slow_experiment(contents, *, config, out_dir, **kwargs):
    time.sleep(30)
    return fast_experiment(contents, config=config, out_dir=out_dir)
```

<!-- file: tests/unit/test_evaluator.py -->
```python
import time

import pytest

from adapt_vision.execution.catalog import ExperimentConfig
from adapt_vision.execution.evaluator import CachedEvaluator, timeout_seconds, upper_cost
from tests.fixtures.experiments import (
    CATALOG,
    failing_experiment,
    fast_experiment,
    slow_experiment,
)

CFG = ExperimentConfig(family="classic", model={"image_size": 32})


def _evaluator(tmp_path, fn, *, seed=0, **kw):
    return CachedEvaluator(None, category="capsule", seed=seed, cache_root=tmp_path,
                           experiment_fn=fn, **kw)


def test_cache_key_is_config_category_seed_and_hit_returns_original_cost(tmp_path):
    """DEC-003 §4 / needs §11.4: önbellek ortak; isabette orijinal (sanal) maliyet döner."""
    ev = _evaluator(tmp_path, fast_experiment)
    first = ev(CFG)
    assert not first.cache_hit and first.ok and first.cost["wall_seconds"] == 1.0
    again = _evaluator(tmp_path, failing_experiment)(CFG)
    assert again.cache_hit and again.cost == first.cost
    assert ev.path_for(CFG) == tmp_path / "capsule" / "seed0" / CFG.key()[:16]
    assert not _evaluator(tmp_path, fast_experiment, seed=1)(CFG).cache_hit


def test_failed_run_is_cached_and_charged(tmp_path):
    """DEC-004 §3: başarısız deney maliyete yazılır ve yeniden oynatmada tekrar koşmaz."""
    first = _evaluator(tmp_path, failing_experiment)(CFG)
    assert not first.ok and first.cost["wall_seconds"] == 2.0
    assert _evaluator(tmp_path, fast_experiment)(CFG).cache_hit


def test_upper_cost_sums_actions_and_timeout_uses_gpu_or_wall():
    """DEC-004 §3: başlangıçtan farkı oluşturan eylemlerin üst maliyetleri toplanır."""
    one = upper_cost(("d_illum_gain",), CATALOG)
    two = upper_cost(("d_illum_gain", "m_pc_coreset_001"), CATALOG)
    extra = CATALOG.get("m_pc_coreset_001").upper_cost["gpu_seconds"]
    assert two["gpu_seconds"] == pytest.approx(one["gpu_seconds"] + extra)
    with pytest.raises(ValueError):
        upper_cost((), CATALOG)
    assert timeout_seconds({"gpu_seconds": 0.0, "wall_seconds": 5.0}) == 5.0
    assert timeout_seconds({"cpu_seconds": 3.0}) is None


def test_isolated_run_times_out_and_records_tool_timeout(tmp_path):
    """DEC-004 §3: rezervi aşan deney durdurulur; harcanan süre maliyettir."""
    ev = _evaluator(tmp_path, slow_experiment, isolate=True)
    t0 = time.perf_counter()
    res = ev(CFG, timeout=1.0)
    assert time.perf_counter() - t0 < 25
    assert not res.ok and res.metrics["error"].startswith("TOOL_TIMEOUT")
    assert res.cost["wall_seconds"] >= 1.0
    assert ev(CFG, timeout=1.0).cache_hit


def test_isolated_run_returns_child_metrics(tmp_path):
    res = _evaluator(tmp_path, fast_experiment, isolate=True)(CFG, timeout=60.0)
    assert res.ok and not res.cache_hit
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_evaluator.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.execution.evaluator`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/execution/evaluator.py -->
```python
"""Ortak deney önbelleği, maliyet üst tahmini ve süreç izolasyonu (needs §9.2, §11.4; DEC-004 §3).

Önbellek anahtarı yapılandırma × kategori × seed'dir (DEC-003 §4). Hedef koşul ve politika
anahtarda yoktur, çünkü bir deney bütün dev koşullarını değerlendirir. Önbellekten gelen sonuçta
orijinal ölçülen maliyet döner: bütçeden sanal (önbelleksiz) maliyet düşülür (needs §11.4).
Başarısız deneyler de önbellekte kalır; kopmada yeniden oynatma aynı sonucu görür.

İzole kipte (Colab) deney `spawn` ile açılan ayrı süreçte koşar ve rezervin süresini aşarsa
durdurulur (`TOOL_TIMEOUT`). Bu kipte `embedder` verilmez: gömme drift'i betimseldir ve
politikalara gitmez (DEC-004 §1).
"""

from __future__ import annotations

import json
import multiprocessing as mp
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from adapt_vision.data.bundle import BundleContents
from adapt_vision.data.corruptions import CorruptionSpec
from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.errors import ErrorCode
from adapt_vision.domain.resources import ResourceUsage
from adapt_vision.execution import experiment
from adapt_vision.execution.catalog import ExperimentConfig
from adapt_vision.storage.atomic import json_bytes

ExperimentFn = Callable[..., dict[str, Any]]


def upper_cost(action_ids: Sequence[str], catalog: ActionCatalog) -> dict[str, float]:
    if not action_ids:
        raise ValueError("başlangıç yapılandırması politika bütçesine yazılmaz (DEC-004 §3)")
    total: dict[str, float] = {}
    for action_id in action_ids:
        spec = catalog.get(action_id)
        if not spec.upper_cost:
            raise ValueError(f"{action_id}: maliyet üst tahmini yok (katalog dondurulmamış)")
        for k, v in spec.upper_cost.items():
            total[k] = total.get(k, 0.0) + v
    return total


def timeout_seconds(cost: Mapping[str, float]) -> float | None:
    limit = max(cost.get("gpu_seconds", 0.0), cost.get("wall_seconds", 0.0))
    return limit if limit > 0 else None


@dataclass(frozen=True)
class Evaluation:
    metrics: dict[str, Any]
    cache_hit: bool

    @property
    def ok(self) -> bool:
        return self.metrics.get("status") == "ok"

    @property
    def cost(self) -> dict[str, float]:
        return ResourceUsage.model_validate(self.metrics["resources"]).budget_vector()


def _load(out_dir: Path, config: ExperimentConfig) -> dict[str, Any] | None:
    path = out_dir / "metrics.json"
    if not path.exists():
        return None
    saved = json.loads(path.read_text(encoding="utf-8"))
    return saved if saved.get("config_key") == config.key() else None


def _child(fn: ExperimentFn, contents, config, out_dir: Path, kwargs: dict[str, Any]) -> None:
    fn(contents, config=config, out_dir=out_dir, **kwargs)


def run_isolated(fn: ExperimentFn, contents, config: ExperimentConfig, out_dir: Path,
                 timeout: float, kwargs: dict[str, Any]) -> dict[str, Any]:
    proc = mp.get_context("spawn").Process(target=_child,
                                           args=(fn, contents, config, out_dir, kwargs))
    start = time.perf_counter()
    proc.start()
    proc.join(timeout)
    if proc.is_alive():
        proc.terminate()
        proc.join()
        wall = time.perf_counter() - start
        cuda = experiment._planned_device(config) == "cuda"
        usage = ResourceUsage(device="cuda" if cuda else "cpu", gpu_seconds=wall if cuda else 0.0,
                              wall_seconds=wall, failed=True)
        failure = {"status": "failed", "config_key": config.key(),
                   "error": f"{ErrorCode.TOOL_TIMEOUT.value}: {timeout:.0f} s aşıldı",
                   "resources": usage.model_dump(mode="json")}
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "metrics.json").write_bytes(json_bytes(failure))
        return failure
    saved = _load(out_dir, config)
    if saved is None:
        raise RuntimeError(f"izole deney sonuç yazmadan bitti (çıkış kodu {proc.exitcode})")
    return saved


class CachedEvaluator:
    def __init__(
        self,
        contents: BundleContents | None,
        *,
        category: str,
        seed: int,
        cache_root: Path,
        conditions: Sequence[CorruptionSpec] = (),
        assets: experiment.ModelAssets | None = None,
        embedder=None,
        n_bootstrap: int = 2000,
        isolate: bool = False,
        experiment_fn: ExperimentFn | None = None,
    ) -> None:
        self.contents = contents
        self.category, self.seed = category, seed
        self.cache_root = cache_root
        self.isolate = isolate
        self._fn = experiment_fn or experiment.run_experiment
        self._kwargs = {"category": category, "seed": seed, "conditions": tuple(conditions),
                        "assets": assets, "embedder": embedder, "n_bootstrap": n_bootstrap}

    def path_for(self, config: ExperimentConfig) -> Path:
        return self.cache_root / self.category / f"seed{self.seed}" / config.key()[:16]

    def __call__(self, config: ExperimentConfig, *, timeout: float | None = None) -> Evaluation:
        out_dir = self.path_for(config)
        saved = _load(out_dir, config)
        if saved is not None:
            return Evaluation(saved, cache_hit=True)
        if self.isolate and timeout is not None:
            metrics = run_isolated(self._fn, self.contents, config, out_dir, timeout,
                                   self._kwargs)
            return Evaluation(metrics, cache_hit=False)
        try:
            metrics = self._fn(self.contents, config=config, out_dir=out_dir, **self._kwargs)
        except Exception:
            saved = _load(out_dir, config)
            if saved is None or saved.get("status") != "failed":
                raise
            metrics = saved
        return Evaluation(metrics, cache_hit=False)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_evaluator.py -q`
Expected: PASS (5 test). Alt süreç testleri Windows'ta birkaç saniye sürer.

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/execution/evaluator.py tests/fixtures/experiments.py tests/unit/test_evaluator.py
git commit -m "feat(execution): ortak deney önbelleği, üst maliyet, izole koşu ve zaman aşımı (PB-24)"
```

---

### Task 5: Hedef skoru, kabul kapısı, aday kuralı ve politika arayüzü

**Files:**
- Create: `src/adapt_vision/policies/__init__.py`, `objective.py`, `candidates.py`, `base.py`
- Test: `tests/unit/test_objective.py`, `tests/unit/test_candidates.py`

**Interfaces:**
- Consumes:
  - `dev_conditions()`, `Tolerances`
  - `ExperimentConfig`, `apply_action`, `applicable`
  - `ActionCatalog`
- Produces:
  - `target_conditions(target) -> tuple[str, ...]`
  - `Outcome(q, clean_auroc, aupro)` ve `.valid`
  - `outcome(metrics, target) -> Outcome`
  - `accepts(candidate, *, incumbent_q, initial, tol) -> bool`
  - `Candidate(action, action_ids, config)`
  - `configurable(catalog, family, families=(D, M)) -> list[ActionSpec]`
  - `ordered(ids, catalog) -> tuple`
  - `with_action(ids, action, catalog) -> tuple`
  - `compose(initial, ids, catalog) -> ExperimentConfig`
  - `neighbors(initial, incumbent_ids, catalog, evaluated) -> list[Candidate]`
  - `Proposal(action_ids | None, rationale)`, `Proposal.stop(r)`, `.is_stop`
  - `PolicyState(spec, catalog, initial, incumbent_ids, incumbent_q, evaluated, history, quality, candidates)` ve `.step`
  - `SelectionPolicy` protokolü: `id`, `neighbor_based`, `propose(state)`, `observe(state, proposal, record | None)`

- [ ] **Step 1: Write the failing tests**

<!-- file: tests/unit/test_objective.py -->
```python
import pytest

from adapt_vision.domain.policy import Tolerances
from adapt_vision.policies.objective import Outcome, accepts, outcome, target_conditions


def _m(status="ok", **aurocs):
    return {"status": status, "results": {
        n: {"image_auroc": v, "aupro": 0.9 if n == "clean" else None} for n, v in aurocs.items()}}


def test_target_conditions_use_dev_severities_only():
    """DEC-004 §2: Q(tür) = s1 ve s2 ortalaması; görülmemiş şiddet (3) dahil değil."""
    assert target_conditions("clean") == ("clean",)
    assert target_conditions("blur") == ("blur_s1", "blur_s2")


def test_outcome_means_target_severities_and_marks_invalid():
    o = outcome(_m(clean=0.95, lighting_s1=0.9, lighting_s2=0.8), "lighting")
    assert o.q == pytest.approx(0.85) and o.clean_auroc == 0.95 and o.aupro == 0.9 and o.valid
    assert not outcome(_m(clean=0.95, lighting_s1=None, lighting_s2=0.8), "lighting").valid
    assert not outcome(_m("failed", clean=0.95), "clean").valid


INIT = Outcome(q=0.80, clean_auroc=0.977, aupro=0.89)


@pytest.mark.parametrize(("cand", "incumbent", "ok"), [
    (Outcome(0.805, 0.977, 0.89), 0.80, True),     # tam 0,005 kazanım
    (Outcome(0.9823, 0.977, 0.89), 0.9773, True),  # kayan nokta payı (0,00499…)
    (Outcome(0.804, 0.977, 0.89), 0.80, False),    # kazanım < 0,005
    (Outcome(0.90, 0.966, 0.89), 0.80, False),     # temiz gerileme > 0,01
    (Outcome(0.90, 0.967, 0.87), 0.80, True),      # iki koruma sınırda
    (Outcome(0.90, 0.977, 0.869), 0.80, False),    # AUPRO düşüşü > 0,02
    (Outcome(0.90, 0.977, None), 0.80, False),     # E0'da AUPRO var, adayda yok
    (Outcome(None, 0.977, 0.89), 0.80, False),     # geçersiz
])
def test_acceptance_gate_dec004(cand, incumbent, ok):
    """DEC-004 §3: kazanım incumbent'a, korumalar E0'a göre ölçülür."""
    assert accepts(cand, incumbent_q=incumbent, initial=INIT, tol=Tolerances()) is ok


def test_gate_skips_aupro_when_e0_has_none():
    init = Outcome(0.8, 0.977, None)
    assert accepts(Outcome(0.9, 0.977, None), incumbent_q=0.8, initial=init, tol=Tolerances())
```

<!-- file: tests/unit/test_candidates.py -->
```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_objective.py tests/unit/test_candidates.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.policies`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/policies/__init__.py -->
```python
"""Seçim politikaları ve politika koşusu döngüsü (needs §11.3–11.4, §12.1; DEC-004)."""
```

<!-- file: src/adapt_vision/policies/objective.py -->
```python
"""Hedef skoru Q ve kabul kapısı (DEC-004 §2–3; needs §11.4).

Kazanım incumbent'a, koruma ölçütleri (temiz AUROC, AUPRO) E0'a göre ölçülür; böylece adım adım
birikmiş kayma önlenir. Karşılaştırmalar 1e-9 kayan nokta payıyla yapılır.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.policy import Target, Tolerances

EPS = 1e-9


def target_conditions(target: Target) -> tuple[str, ...]:
    if target == "clean":
        return ("clean",)
    return tuple(c.name for c in dev_conditions() if c.kind.value == target)


@dataclass(frozen=True)
class Outcome:
    q: float | None
    clean_auroc: float | None
    aupro: float | None

    @property
    def valid(self) -> bool:
        return self.q is not None and self.clean_auroc is not None


def outcome(metrics: Mapping[str, Any], target: Target) -> Outcome:
    if metrics.get("status") != "ok":
        return Outcome(None, None, None)
    results = metrics.get("results", {})
    values = [results.get(name, {}).get("image_auroc") for name in target_conditions(target)]
    q = None if any(v is None for v in values) else sum(values) / len(values)
    clean = results.get("clean", {})
    return Outcome(q, clean.get("image_auroc"), clean.get("aupro"))


def accepts(candidate: Outcome, *, incumbent_q: float, initial: Outcome, tol: Tolerances) -> bool:
    if not candidate.valid or not initial.valid:
        return False
    if candidate.q - incumbent_q < tol.min_gain - EPS:
        return False
    if candidate.clean_auroc < initial.clean_auroc - tol.clean_regression - EPS:
        return False
    if initial.aupro is not None and (
            candidate.aupro is None or candidate.aupro < initial.aupro - tol.aupro_drop - EPS):
        return False
    return True
```

<!-- file: src/adapt_vision/policies/candidates.py -->
```python
"""Aday yapılandırmalar (DEC-004 §3): incumbent'a tek bir D/M eylemi eklenir.

Bir yapılandırma, başlangıçtan farkını oluşturan eylem kümesiyle (katalog sırasında) tanımlanır.
Aynı yapılandırma anahtarını değiştiren eski eylem yenisiyle yer değiştirir. Koşuda daha önce
değerlendirilmiş yapılandırmalar aday değildir; kural bütün politikalar için aynıdır.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from adapt_vision.domain.actions import ActionCatalog, ActionSpec
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.execution.catalog import ExperimentConfig, applicable, apply_action

FIT_FAMILIES = (ActionFamily.DATA, ActionFamily.MODEL)


@dataclass(frozen=True)
class Candidate:
    action: str
    action_ids: tuple[str, ...]
    config: ExperimentConfig


def configurable(catalog: ActionCatalog, family: ModelFamily,
                 families: Sequence[ActionFamily] = FIT_FAMILIES) -> list[ActionSpec]:
    return [a for a in catalog.actions if a.family in families and applicable(a, family)]


def ordered(ids: Collection[str], catalog: ActionCatalog) -> tuple[str, ...]:
    position = {a.id: i for i, a in enumerate(catalog.actions)}
    return tuple(sorted(set(ids), key=position.__getitem__))


def with_action(ids: Sequence[str], action: str, catalog: ActionCatalog) -> tuple[str, ...]:
    keys = set(catalog.get(action).changes)
    kept = [i for i in ids if not keys & set(catalog.get(i).changes)]
    return ordered([*kept, action], catalog)


def compose(initial: ExperimentConfig, ids: Sequence[str],
            catalog: ActionCatalog) -> ExperimentConfig:
    seen: set[str] = set()
    config = initial
    for action_id in ordered(ids, catalog):
        action = catalog.get(action_id)
        if seen & set(action.changes):
            raise ValueError(f"aynı yapılandırma anahtarını değiştiren eylemler: {list(ids)}")
        seen |= set(action.changes)
        config = apply_action(config, action)
    return config


def neighbors(initial: ExperimentConfig, incumbent_ids: Sequence[str], catalog: ActionCatalog,
              evaluated: Collection[str]) -> list[Candidate]:
    out: list[Candidate] = []
    seen: set[str] = set()
    for action in configurable(catalog, initial.family):
        if action.id in incumbent_ids:
            continue
        ids = with_action(incumbent_ids, action.id, catalog)
        config = compose(initial, ids, catalog)
        key = config.key()
        if key in evaluated or key in seen:
            continue
        seen.add(key)
        out.append(Candidate(action.id, ids, config))
    return out
```

<!-- file: src/adapt_vision/policies/base.py -->
```python
"""Seçim politikası arayüzü (needs §11.4 `select_with_frozen_policy`, §12.1; DEC-004).

Politika yalnız seçer. Bütçe, aday kuralı, kabul kapısı ve durma koşulları `runner` tarafından
bütün politikalara aynı biçimde uygulanır. Komşuluk tabanlı politikalar `state.candidates`
içinden seçer; bu liste değerlendirilmemiş ve bütçeye sığan adaylardır.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.policy import PolicyRunSpec, QualitySignal, StepRecord
from adapt_vision.execution.catalog import ExperimentConfig
from adapt_vision.policies.candidates import Candidate


@dataclass(frozen=True)
class Proposal:
    action_ids: tuple[str, ...] | None
    rationale: str

    @classmethod
    def stop(cls, rationale: str) -> Proposal:
        return cls(None, rationale)

    @property
    def is_stop(self) -> bool:
        return self.action_ids is None


@dataclass
class PolicyState:
    spec: PolicyRunSpec
    catalog: ActionCatalog
    initial: ExperimentConfig
    incumbent_ids: tuple[str, ...] = ()
    incumbent_q: float = 0.0
    evaluated: dict[str, float | None] = field(default_factory=dict)
    history: list[StepRecord] = field(default_factory=list)
    quality: QualitySignal | None = None
    candidates: list[Candidate] = field(default_factory=list)

    @property
    def step(self) -> int:
        return len(self.history) + 1


class SelectionPolicy(Protocol):
    id: str
    neighbor_based: bool

    def propose(self, state: PolicyState) -> Proposal: ...

    def observe(self, state: PolicyState, proposal: Proposal,
                record: StepRecord | None) -> None: ...
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/unit/test_objective.py tests/unit/test_candidates.py -q`
Expected: PASS (13 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/policies tests/unit/test_objective.py tests/unit/test_candidates.py
git commit -m "feat(policies): hedef skoru, kabul kapısı, aday kuralı ve politika arayüzü (PB-25)"
```

---

### Task 6: E0, E1, B0 ve B1 politikaları

**Files:**
- Create: `src/adapt_vision/policies/fixed.py`, `src/adapt_vision/policies/random_search.py`
- Test: `tests/unit/test_policies_simple.py`

**Interfaces:**
- Consumes: `PolicyState`, `Proposal` (Task 5)
- Produces:
  - `E1_ORDER`, `B0_ORDER`
  - `next_in_order(order, state, tried) -> Proposal | None`
  - `NoAdaptation()` (`id="e0"`, `neighbor_based=False`)
  - `FixedOrder(policy_id, order)`
  - `RandomSearch()` (`id="b1"`)

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_policies_simple.py -->
```python
import pytest

pytest.importorskip("anomalib")

from adapt_vision.domain.policy import PolicyRunSpec  # noqa: E402
from adapt_vision.execution.catalog import catalog_sha256, initial_config  # noqa: E402
from adapt_vision.policies.base import PolicyState  # noqa: E402
from adapt_vision.policies.candidates import neighbors  # noqa: E402
from adapt_vision.policies.fixed import B0_ORDER, E1_ORDER, FixedOrder, NoAdaptation  # noqa: E402
from adapt_vision.policies.random_search import RandomSearch  # noqa: E402
from tests.fixtures.experiments import CATALOG  # noqa: E402


def state(policy_id, seed=0, incumbent=()):
    spec = PolicyRunSpec(policy_id=policy_id, family="patchcore", category="capsule",
                         target="lighting", seed=seed, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"gpu_seconds": 7200.0})
    init = initial_config("patchcore")
    s = PolicyState(spec=spec, catalog=CATALOG, initial=init, incumbent_ids=incumbent,
                    incumbent_q=0.8, evaluated={init.key(): 0.8})
    s.candidates = neighbors(init, incumbent, CATALOG, s.evaluated)
    return s


def test_e0_stops_without_adaptation():
    """needs §12.1 E0: adaptasyon yok."""
    p = NoAdaptation()
    assert p.id == "e0" and not p.neighbor_based and p.propose(state("e0")).is_stop


def test_fixed_orders_follow_dec004_and_skip_unavailable():
    """DEC-004 §4: B0 karma dönüşümlü sıra; E1 yalnız veri eylemleri."""
    assert B0_ORDER[:2] == ("d_illum_gain", "m_pc_coreset_025")
    assert all(a.startswith("d_") for a in E1_ORDER)
    p, s = FixedOrder("b0", B0_ORDER), state("b0")
    assert p.propose(s).action_ids == ("d_illum_gain",)
    s.candidates = [c for c in s.candidates if c.action != "m_pc_coreset_025"]  # bütçeye sığmıyor
    assert p.propose(s).action_ids == ("d_illum_flatfield",)
    e1, s1, picked = FixedOrder("e1", E1_ORDER), state("e1"), []
    while not (prop := e1.propose(s1)).is_stop:
        picked.append(prop.action_ids[0])
    assert picked == list(E1_ORDER)


def test_random_search_is_seeded_by_seed_and_step():
    """DEC-004 §4 B1: (seed, adım) tohumlu eşit olasılıklı seçim; yeniden oynatmada aynı."""
    picks = [RandomSearch().propose(state("b1", seed=s)).action_ids for s in range(6)]
    assert picks == [RandomSearch().propose(state("b1", seed=s)).action_ids for s in range(6)]
    assert len(set(picks)) > 1
    assert set(picks) <= {c.action_ids for c in state("b1").candidates}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_policies_simple.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.policies.fixed`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/policies/fixed.py -->
```python
"""Sabit sıra politikaları: E0, E1 ve B0 ≡ E3 (DEC-004 §4; needs §12.1).

Sıralar sonuç görülmeden, veri ve model eylemleri dönüşümlü olacak biçimde yazıldı. Her eylem bir
kez denenir; o an aday listesinde olmayan (değerlendirilmiş, uygulanamaz veya bütçeye sığmayan)
eylem atlanır ve yeniden denenmez (bütçe yalnız azalır).
"""

from __future__ import annotations

from collections.abc import Sequence

from adapt_vision.domain.policy import StepRecord
from adapt_vision.policies.base import PolicyState, Proposal

E1_ORDER = ("d_illum_gain", "d_illum_flatfield", "d_aug_photometric", "d_resize_320")
B0_ORDER = ("d_illum_gain", "m_pc_coreset_025", "d_illum_flatfield", "m_pc_neighbors_3",
            "d_aug_photometric", "m_pc_coreset_001", "d_resize_320")


def next_in_order(order: Sequence[str], state: PolicyState, tried: set[str]) -> Proposal | None:
    by_action = {c.action: c for c in state.candidates}
    for position, action in enumerate(order, start=1):
        if action in tried:
            continue
        tried.add(action)
        if action in by_action:
            return Proposal(by_action[action].action_ids,
                            f"sıra {position}/{len(order)}: {action}")
    return None


class NoAdaptation:
    id = "e0"
    neighbor_based = False

    def propose(self, state: PolicyState) -> Proposal:
        return Proposal.stop("E0: adaptasyon yok (needs §12.1)")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None


class FixedOrder:
    neighbor_based = True

    def __init__(self, policy_id: str, order: Sequence[str]) -> None:
        self.id = policy_id
        self.order = tuple(order)
        self._tried: set[str] = set()

    def propose(self, state: PolicyState) -> Proposal:
        return next_in_order(self.order, state, self._tried) or Proposal.stop("sabit sıra tükendi")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None
```

<!-- file: src/adapt_vision/policies/random_search.py -->
```python
"""B1: bütçe kontrollü rastgele arama (DEC-004 §4; needs §12.1).

Uygun adaylar arasından eşit olasılıkla seçer. RNG her adımda (seed, adım) ile yeniden kurulur;
böylece kopmadan sonra yeniden oynatma aynı seçimleri üretir.
"""

from __future__ import annotations

import numpy as np

from adapt_vision.domain.policy import StepRecord
from adapt_vision.policies.base import PolicyState, Proposal


class RandomSearch:
    id = "b1"
    neighbor_based = True

    def propose(self, state: PolicyState) -> Proposal:
        rng = np.random.default_rng([state.spec.seed, state.step])
        choice = state.candidates[int(rng.integers(len(state.candidates)))]
        return Proposal(choice.action_ids,
                        f"rastgele: {choice.action} ({len(state.candidates)} uygun aday)")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_policies_simple.py -q`
Expected: PASS (3 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/policies/fixed.py src/adapt_vision/policies/random_search.py tests/unit/test_policies_simple.py
git commit -m "feat(policies): E0, E1, B0 sabit sıra ve B1 rastgele arama (PB-25)"
```

---

### Task 7: TPE politikaları (B2, E2)

**Files:**
- Modify: `pyproject.toml` (`dependencies`'e `"optuna>=4.0"`), `uv.lock` (`uv lock`)
- Create: `src/adapt_vision/policies/tpe.py`
- Test: `tests/unit/test_policies_tpe.py`

**Interfaces:**
- Consumes: `configurable`, `ordered`, `compose` (Task 5)
- Produces:
  - `NONE = "none"`, `MAX_SAMPLES = 50`
  - `search_space(catalog, family, families) -> dict[str, tuple[str, ...]]`
  - `TpeSearch(policy_id, families, n_startup_trials=3)`; `neighbor_based=False`; `.study` (optuna `Study` | None)

- [ ] **Step 1: Add dependency**

Run: `uv add "optuna>=4.0"`
Expected: `pyproject.toml` ve `uv.lock` güncellenir.

- [ ] **Step 2: Write the failing test**

<!-- file: tests/unit/test_policies_tpe.py -->
```python
import pytest

pytest.importorskip("anomalib")

from optuna.trial import TrialState  # noqa: E402

from adapt_vision.domain.enums import ActionFamily  # noqa: E402
from adapt_vision.domain.policy import PolicyRunSpec, StepRecord  # noqa: E402
from adapt_vision.execution.catalog import catalog_sha256, initial_config  # noqa: E402
from adapt_vision.policies.base import PolicyState  # noqa: E402
from adapt_vision.policies.candidates import compose  # noqa: E402
from adapt_vision.policies.tpe import TpeSearch, search_space  # noqa: E402
from tests.fixtures.experiments import CATALOG  # noqa: E402

D, M = ActionFamily.DATA, ActionFamily.MODEL


def state(policy_id, seed=0):
    spec = PolicyRunSpec(policy_id=policy_id, family="patchcore", category="capsule",
                         target="lighting", seed=seed, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"gpu_seconds": 7200.0})
    init = initial_config("patchcore")
    return PolicyState(spec=spec, catalog=CATALOG, initial=init, incumbent_q=0.8,
                       evaluated={init.key(): 0.8})


def feed(policy, s, q_of, limit=20):
    """Önerileri sahte Q ile besler; önerilen eylem kümelerini döndürür."""
    seen = []
    for _ in range(limit):
        prop = policy.propose(s)
        if prop.is_stop:
            break
        key = compose(s.initial, prop.action_ids, CATALOG).key()
        assert key not in s.evaluated, "TPE değerlendirilmiş yapılandırmayı yeniden önerdi"
        q = q_of(prop.action_ids)
        s.evaluated[key] = q
        record = StepRecord(step=s.step, kind="fit", action_ids=prop.action_ids, config_key=key,
                            status="rejected", q_target=q, cost={}, rationale=prop.rationale,
                            incumbent_q=s.incumbent_q, spent_after={})
        s.history.append(record)
        policy.observe(s, prop, record)
        seen.append(prop.action_ids)
    return seen


def test_search_space_is_derived_from_catalog():
    """DEC-004 §4 / needs §12.1: B2 karma uzay, E2 yalnız model; seçenekler katalog eylemleri."""
    mixed = search_space(CATALOG, "patchcore", (D, M))
    assert mixed["preprocess.illumination"] == ("none", "d_illum_gain", "d_illum_flatfield")
    assert mixed["model.coreset_ratio"] == ("none", "m_pc_coreset_001", "m_pc_coreset_025")
    model_only = search_space(CATALOG, "patchcore", (M,))
    assert set(model_only) == {"model.coreset_ratio", "model.num_neighbors"}


def test_tpe_is_deterministic_and_never_repeats_a_config():
    """DEC-004 §3: yeniden oynatma için aynı seed aynı öneri dizisini üretir."""
    def run():
        return feed(TpeSearch("b2", (D, M)), state("b2"), lambda ids: 0.8 + 0.01 * len(ids), 8)

    first = run()
    assert first == run() and len(first) == 8


def test_e2_exhausts_small_model_space_then_stops():
    """E2 uzayı 3 × 2 − 1 = 5 yeni yapılandırma; tükenince durur (MAX_SAMPLES)."""
    seen = feed(TpeSearch("e2", (M,)), state("e2"), lambda ids: 0.8)
    assert len(seen) == len(set(seen)) == 5
    assert all(a.startswith("m_pc_") for ids in seen for a in ids)


def test_unaffordable_proposal_is_told_as_failed():
    p, s = TpeSearch("b2", (D, M)), state("b2")
    prop = p.propose(s)
    p.observe(s, prop, None)
    assert p.study.trials[-1].state is TrialState.FAIL
```

- [ ] **Step 3: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_policies_tpe.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.policies.tpe`

- [ ] **Step 4: Write minimal implementation**

<!-- file: src/adapt_vision/policies/tpe.py -->
```python
"""TPE politikaları: B2 (karma) ve E2 (yalnız model, klasik HPO) (DEC-004 §4; needs §12.1).

Arama uzayı katalogdan türetilir. Her yapılandırma anahtarı için ya "değiştirme" ya da o anahtarı
değiştiren katalog eylemlerinden biri seçilir. B2 böylece diğer politikalarla aynı karma kataloğa
erişir. Koşuda daha önce görülen yapılandırma yeniden koşulmaz; kayıtlı değeri TPE'ye bildirilir.
Art arda `MAX_SAMPLES` örnekte yeni yapılandırma çıkmazsa politika durur. Sampler seed'lidir ve
tek iş parçacığında çalışır; yeniden oynatma aynı öneri dizisini üretir.
"""

from __future__ import annotations

from collections.abc import Sequence

import optuna
from optuna.distributions import CategoricalDistribution
from optuna.trial import Trial, TrialState

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.policy import StepRecord
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.policies.base import PolicyState, Proposal
from adapt_vision.policies.candidates import compose, configurable, ordered

NONE = "none"
MAX_SAMPLES = 50


def search_space(catalog: ActionCatalog, family: ModelFamily,
                 families: Sequence[ActionFamily]) -> dict[str, tuple[str, ...]]:
    space: dict[str, list[str]] = {}
    for action in configurable(catalog, family, families):
        if len(action.changes) != 1:
            raise ValueError(f"{action.id}: TPE uzayı tek anahtarlı eylem gerektirir")
        (key,) = action.changes
        space.setdefault(key, [NONE]).append(action.id)
    return {key: tuple(choices) for key, choices in space.items()}


class TpeSearch:
    neighbor_based = False

    def __init__(self, policy_id: str, families: Sequence[ActionFamily],
                 n_startup_trials: int = 3) -> None:
        self.id = policy_id
        self.families = tuple(families)
        self.n_startup_trials = n_startup_trials
        self.study: optuna.Study | None = None
        self._dists: dict[str, CategoricalDistribution] = {}
        self._pending: Trial | None = None

    def _ensure(self, state: PolicyState) -> optuna.Study:
        if self.study is None:
            optuna.logging.set_verbosity(optuna.logging.WARNING)
            space = search_space(state.catalog, state.spec.family, self.families)
            self._dists = {k: CategoricalDistribution(v) for k, v in space.items()}
            sampler = optuna.samplers.TPESampler(seed=state.spec.seed,
                                                 n_startup_trials=self.n_startup_trials)
            self.study = optuna.create_study(direction="maximize", sampler=sampler)
        return self.study

    def propose(self, state: PolicyState) -> Proposal:
        study = self._ensure(state)
        for _ in range(MAX_SAMPLES):
            trial = study.ask(self._dists)
            ids = ordered([v for v in trial.params.values() if v != NONE], state.catalog)
            key = compose(state.initial, ids, state.catalog).key()
            if key in state.evaluated:
                q = state.evaluated[key]
                if q is None:
                    study.tell(trial, state=TrialState.FAIL)
                else:
                    study.tell(trial, q)
                continue
            self._pending = trial
            return Proposal(ids, f"TPE deneme {trial.number}: {', '.join(ids)}")
        return Proposal.stop(f"TPE: {MAX_SAMPLES} örnekte yeni yapılandırma yok")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        trial, self._pending = self._pending, None
        if trial is None or self.study is None:
            return
        if record is None or record.q_target is None:
            self.study.tell(trial, state=TrialState.FAIL)
        else:
            self.study.tell(trial, record.q_target)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_policies_tpe.py -q`
Expected: PASS (4 test)

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock src/adapt_vision/policies/tpe.py tests/unit/test_policies_tpe.py
git commit -m "feat(policies): B2/E2 TPE araması, katalogdan türetilen uzay (PB-25)"
```

---

### Task 8: B6 kural tabanlı yönlendirici

**Files:**
- Create: `src/adapt_vision/policies/rule.py`
- Test: `tests/unit/test_policies_rule.py`

**Interfaces:**
- Consumes: `next_in_order`, `B0_ORDER` (Task 6), `QualitySignal`
- Produces:
  - `QUALITY_ACTION = "a_quality_profile"`
  - `rule_order(signal) -> tuple[str, ...]`
  - `RuleBased()` (`id="b6"`, `neighbor_based=True`)

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_policies_rule.py -->
```python
import pytest

pytest.importorskip("anomalib")

from adapt_vision.domain.policy import PolicyRunSpec, QualitySignal  # noqa: E402
from adapt_vision.execution.catalog import catalog_sha256, initial_config  # noqa: E402
from adapt_vision.policies.base import PolicyState  # noqa: E402
from adapt_vision.policies.candidates import neighbors  # noqa: E402
from adapt_vision.policies.fixed import B0_ORDER  # noqa: E402
from adapt_vision.policies.rule import RuleBased, rule_order  # noqa: E402
from tests.fixtures.experiments import CATALOG  # noqa: E402


def sig(status, feats=()):
    return QualitySignal(target="lighting", status=status, drifted_features=feats, n_images=53)


def test_rule_order_maps_signal_to_actions():
    """DEC-004 §4 B6: fotometrik → ışık; keskinlik → çözünürlük/augmentasyon; yoksa → model."""
    assert rule_order(sig("drift", ("brightness_mean",)))[:2] == ("d_illum_gain",
                                                                  "d_illum_flatfield")
    assert rule_order(sig("drift", ("blur_laplacian_var",)))[:2] == ("d_resize_320",
                                                                     "d_aug_photometric")
    both = rule_order(sig("drift", ("blur_laplacian_var", "contrast_std")))
    assert both[:4] == ("d_illum_gain", "d_illum_flatfield", "d_resize_320", "d_aug_photometric")
    for status in ("no_drift", "insufficient_samples", "not_applicable"):
        order = rule_order(sig(status))
        assert order[:3] == ("m_pc_coreset_025", "m_pc_neighbors_3", "m_pc_coreset_001")
        assert sorted(order) == sorted(B0_ORDER)


def test_rule_policy_asks_for_quality_signal_first():
    spec = PolicyRunSpec(policy_id="b6", family="patchcore", category="capsule",
                         target="lighting", seed=0, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"gpu_seconds": 7200.0})
    init = initial_config("patchcore")
    s = PolicyState(spec=spec, catalog=CATALOG, initial=init, incumbent_q=0.8,
                    evaluated={init.key(): 0.8})
    s.candidates = neighbors(init, (), CATALOG, s.evaluated)
    p = RuleBased()
    assert p.propose(s).action_ids == ("a_quality_profile",)
    s.quality = sig("drift", ("brightness_mean",))
    assert p.propose(s).action_ids == ("d_illum_gain",)
    assert p.propose(s).action_ids == ("d_illum_flatfield",)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_policies_rule.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.policies.rule`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/policies/rule.py -->
```python
"""B6: LLM'siz kural tabanlı data/model yönlendirici (DEC-004 §4; needs §12.1).

Önce `a_quality_profile` ile göreli drift sinyali alınır (DEC-004 §1). Sürüklenen özellik
ailesine göre eylem sırası kurulur; ardından kalan eylemler B0 sırasıyla denenir. B6, kalite
sinyalinin LLM olmadan ne kadar katkı sağladığını ölçen referanstır.
"""

from __future__ import annotations

from adapt_vision.domain.policy import QualitySignal, StepRecord
from adapt_vision.policies.base import PolicyState, Proposal
from adapt_vision.policies.fixed import B0_ORDER, next_in_order

QUALITY_ACTION = "a_quality_profile"
PHOTOMETRIC = frozenset({"brightness_mean", "contrast_std", "clipped_fraction"})
SHARPNESS = frozenset({"blur_laplacian_var"})
ILLUMINATION_ACTIONS = ("d_illum_gain", "d_illum_flatfield")
SHARPNESS_ACTIONS = ("d_resize_320", "d_aug_photometric")
MODEL_ACTIONS = ("m_pc_coreset_025", "m_pc_neighbors_3", "m_pc_coreset_001")


def rule_order(signal: QualitySignal) -> tuple[str, ...]:
    drifted = set(signal.drifted_features) if signal.status == "drift" else set()
    first: list[str] = []
    if drifted & PHOTOMETRIC:
        first += ILLUMINATION_ACTIONS
    if drifted & SHARPNESS:
        first += SHARPNESS_ACTIONS
    if not first:
        first += MODEL_ACTIONS
    return tuple(dict.fromkeys([*first, *B0_ORDER]))


class RuleBased:
    id = "b6"
    neighbor_based = True

    def __init__(self) -> None:
        self._tried: set[str] = set()

    def propose(self, state: PolicyState) -> Proposal:
        if state.quality is None:
            return Proposal((QUALITY_ACTION,), "kalite sinyali alınıyor (DEC-004 §1)")
        proposal = next_in_order(rule_order(state.quality), state, self._tried)
        if proposal is None:
            return Proposal.stop("kural listesi tükendi")
        drifted = ",".join(state.quality.drifted_features) or "-"
        return Proposal(proposal.action_ids,
                        f"kural: sinyal={state.quality.status} [{drifted}] → {proposal.rationale}")

    def observe(self, state: PolicyState, proposal: Proposal, record: StepRecord | None) -> None:
        return None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_policies_rule.py -q`
Expected: PASS (2 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/policies/rule.py tests/unit/test_policies_rule.py
git commit -m "feat(policies): B6 kural tabanlı yönlendirici, göreli kalite sinyaliyle (PB-25)"
```

---

### Task 9: Politika koşusu döngüsü

**Files:**
- Create: `src/adapt_vision/policies/runner.py`
- Modify: `src/adapt_vision/storage/atomic.py` (`replace_bytes_atomic`: türev çıktıyı atomik yeniden yazar; `write_bytes_atomic` yayın semantiğini korur)
- Test: `tests/unit/test_runner.py`, `tests/unit/test_atomic.py`

**Interfaces:**
- Consumes:
  - `BudgetLedger` (Task 2)
  - `Evaluation`, `upper_cost`, `timeout_seconds` (Task 4)
  - `outcome`, `accepts` (Task 5)
  - `neighbors`, `compose`, `ordered` (Task 5)
  - `PolicyState`, `SelectionPolicy` (Task 5)
  - `EventLog`, `make_event`
  - `catalog_sha256`, `initial_config`
  - `ResourceMeter`
- Produces:
  - `policy_run_id(spec) -> str`
  - `run_policy(spec, policy, *, catalog, evaluate, out_dir, analyze=None, clock=None) -> PolicyRunResult`
  - Çıktılar: `out_dir/trace.jsonl`, `out_dir/result.json`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_runner.py -->
```python
import json

import pytest

pytest.importorskip("anomalib")

from adapt_vision.domain.enums import ActionFamily  # noqa: E402
from adapt_vision.domain.errors import ArtifactMismatch  # noqa: E402
from adapt_vision.domain.policy import PolicyRunSpec, QualitySignal  # noqa: E402
from adapt_vision.domain.resources import ResourceUsage  # noqa: E402
from adapt_vision.execution.catalog import (  # noqa: E402
    build_catalog_v1,
    catalog_sha256,
    initial_config,
)
from adapt_vision.execution.evaluator import Evaluation  # noqa: E402
from adapt_vision.policies.candidates import compose  # noqa: E402
from adapt_vision.policies.fixed import B0_ORDER, FixedOrder, NoAdaptation  # noqa: E402
from adapt_vision.policies.random_search import RandomSearch  # noqa: E402
from adapt_vision.policies.rule import RuleBased  # noqa: E402
from adapt_vision.policies.runner import run_policy  # noqa: E402
from adapt_vision.policies.tpe import TpeSearch  # noqa: E402
from tests.fixtures.experiments import CATALOG  # noqa: E402

PC = initial_config("patchcore")
BASE = (0.97, 0.80, 0.89)  # temiz AUROC, Q(lighting), AUPRO


def ids_key(*ids):
    return compose(PC, ids, CATALOG).key()


class FakeEvaluator:
    """Yapılandırmaya göre sentetik metrik üretir; gerçek koşuları sayar, önbelleği taklit eder."""

    def __init__(self, table=None, *, q_fn=None, cost=100.0, fail=()):
        self.table, self.q_fn, self.cost = table or {}, q_fn, cost
        self.fail = set(fail)
        self.runs, self.cache = [], {}

    def __call__(self, config, *, timeout=None):
        key = config.key()
        if key in self.cache:
            return Evaluation(self.cache[key], cache_hit=True)
        self.runs.append(key)
        clean, q, aupro = self.table.get(key, BASE)
        if self.q_fn is not None and key != PC.key():
            q = self.q_fn(len(self.runs))
        status = "failed" if key in self.fail else "ok"
        metrics = {"status": status, "config_key": key, "results": {
            "clean": {"image_auroc": clean, "aupro": aupro},
            "lighting_s1": {"image_auroc": q}, "lighting_s2": {"image_auroc": q}},
            "resources": ResourceUsage(device="cuda", gpu_seconds=self.cost,
                                       wall_seconds=self.cost).model_dump(mode="json")}
        self.cache[key] = metrics
        return Evaluation(metrics, cache_hit=False)


def spec(policy_id, **kw):
    base = {"policy_id": policy_id, "family": "patchcore", "category": "capsule",
            "target": "lighting", "seed": 0, "catalog_sha256": catalog_sha256(CATALOG),
            "budget": {"gpu_seconds": 7200.0}}
    return PolicyRunSpec(**{**base, **kw})


def test_b0_accepts_gain_and_stops_on_patience(tmp_path):
    """needs §11.4 / DEC-004 §3: kabul kapısı, 3 ardışık kazanımsız deneyde durma; E0 ücretsiz."""
    ev = FakeEvaluator({ids_key("d_illum_gain"): (0.97, 0.85, 0.89)})
    res = run_policy(spec("b0"), FixedOrder("b0", B0_ORDER), catalog=CATALOG, evaluate=ev,
                     out_dir=tmp_path)
    assert [s.status for s in res.steps] == ["accepted", "rejected", "rejected", "rejected"]
    assert res.stop_reason == "patience" and res.n_fits == 4
    assert res.incumbent_action_ids == ("d_illum_gain",) and res.incumbent_q == pytest.approx(0.85)
    assert res.spent["gpu_seconds"] == 400.0 and res.initial_q == pytest.approx(0.80)
    trace = (tmp_path / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(trace) == 5  # 4 adım + bitiş
    assert json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))["n_fits"] == 4


def test_budget_filters_candidates_and_exhausts(tmp_path):
    """DEC-004 §3: rezerve edilemeyen aday seçilemez; aday kalmazsa budget_exhausted."""
    ev = FakeEvaluator()
    res = run_policy(spec("b0", budget={"gpu_seconds": 120.0}), FixedOrder("b0", B0_ORDER),
                     catalog=CATALOG, evaluate=ev, out_dir=tmp_path)
    assert [s.action_ids for s in res.steps] == [("m_pc_coreset_001",)]  # tek uygun (115 s)
    assert res.stop_reason == "budget_exhausted" and res.n_fits == 1


def test_max_fits_and_failed_runs_are_charged(tmp_path):
    """needs §11.4: başarısız işler maliyete dahil; patience sayacını etkilemez."""
    ev = FakeEvaluator(q_fn=lambda n: 0.80 + 0.01 * n, fail={ids_key("d_illum_gain")})
    res = run_policy(spec("b0", max_fits=3), FixedOrder("b0", B0_ORDER), catalog=CATALOG,
                     evaluate=ev, out_dir=tmp_path)
    assert [s.status for s in res.steps] == ["failed", "accepted", "accepted"]
    assert res.stop_reason == "max_fits" and res.spent["gpu_seconds"] == 300.0


def test_e0_spends_nothing_and_keeps_initial(tmp_path):
    res = run_policy(spec("e0"), NoAdaptation(), catalog=CATALOG, evaluate=FakeEvaluator(),
                     out_dir=tmp_path)
    assert res.stop_reason == "policy_stop" and res.n_fits == 0 and res.steps == ()
    assert res.incumbent_config_key == PC.key() and res.spent["gpu_seconds"] == 0.0


def test_b6_analysis_step_is_charged_but_not_a_fit(tmp_path):
    """needs §11.1 A eylemi: bütçeye dahil, fit sayılmaz."""
    signal = QualitySignal(target="lighting", status="drift",
                           drifted_features=("brightness_mean",), n_images=53)
    res = run_policy(spec("b6", max_fits=1), RuleBased(), catalog=CATALOG,
                     evaluate=FakeEvaluator(), out_dir=tmp_path, analyze=lambda: signal)
    assert [s.kind for s in res.steps] == ["analysis", "fit"]
    assert res.steps[0].status == "analysis" and res.steps[1].action_ids == ("d_illum_gain",)
    assert res.n_fits == 1


def test_replay_reuses_cache_and_reproduces_decisions(tmp_path):
    """DEC-004 §3: kopmada yeniden oynatma; deney yeniden koşmaz, kararlar aynı."""
    ev = FakeEvaluator(q_fn=lambda n: 0.80 + 0.003 * n)
    families = (ActionFamily.DATA, ActionFamily.MODEL)
    first = run_policy(spec("b2"), TpeSearch("b2", families), catalog=CATALOG, evaluate=ev,
                       out_dir=tmp_path)
    n_runs = len(ev.runs)
    again = run_policy(spec("b2"), TpeSearch("b2", families), catalog=CATALOG, evaluate=ev,
                       out_dir=tmp_path)
    assert len(ev.runs) == n_runs
    assert [s.action_ids for s in again.steps] == [s.action_ids for s in first.steps]
    assert all(s.cache_hit for s in again.steps) and again.spent == first.spent
    trace = (tmp_path / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(trace) == len(again.steps) + 1  # iz yeniden yazılır, eklenmez


def test_guards_against_wrong_catalog_and_policy(tmp_path):
    with pytest.raises(ArtifactMismatch):
        run_policy(spec("b1"), RandomSearch(), catalog=build_catalog_v1(),
                   evaluate=FakeEvaluator(), out_dir=tmp_path)
    with pytest.raises(ValueError):
        run_policy(spec("b0"), RandomSearch(), catalog=CATALOG, evaluate=FakeEvaluator(),
                   out_dir=tmp_path)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_runner.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.policies.runner`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/policies/runner.py -->
```python
"""Politika koşusu döngüsü (needs §11.4; DEC-004 §3).

Döngü bütün politikalar için aynıdır. Bütçe, aday kuralı, kabul kapısı ve durma koşulları
politikadan bağımsız uygulanır; politika yalnız seçer. E0 değerlendirmesi ortaktır ve bütçeye
yazılmaz. Karar izi `trace.jsonl`'e, özet `result.json`'a yazılır. Kopmada aynı önbellekle yeniden
çağırmak yeterlidir: politikalar deterministiktir, tamamlanmış deneyler önbellekten gelir. İz
dosyası her koşuda yeniden yazılır. Analiz eylemi ucuzdur ve yeniden oynatmada tekrar ölçülür.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.errors import ArtifactMismatch
from adapt_vision.domain.policy import (
    PolicyRunResult,
    PolicyRunSpec,
    QualitySignal,
    StepRecord,
    StepStatus,
    StopReason,
)
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.execution.catalog import ExperimentConfig, catalog_sha256, initial_config
from adapt_vision.execution.evaluator import Evaluation, timeout_seconds, upper_cost
from adapt_vision.execution.resources import ResourceMeter
from adapt_vision.policies.base import PolicyState, Proposal, SelectionPolicy
from adapt_vision.policies.candidates import compose, neighbors, ordered
from adapt_vision.policies.objective import Outcome, accepts, outcome
from adapt_vision.storage.atomic import json_bytes, replace_bytes_atomic
from adapt_vision.storage.events import EventLog, make_event
from adapt_vision.storage.hashing import content_id, sha256_json

Evaluate = Callable[..., Evaluation]
Analyze = Callable[[], QualitySignal]
QUALITY_ACTION = "a_quality_profile"
MAX_UNAFFORDABLE = 10


def policy_run_id(spec: PolicyRunSpec) -> str:
    return content_id("prun", sha256_json(spec.model_dump(mode="json")))


def _status(ev: Evaluation, out: Outcome, state: PolicyState, base: Outcome,
            spec: PolicyRunSpec) -> StepStatus:
    if not ev.ok:
        return "failed"
    if not out.valid:
        return "invalid"
    if accepts(out, incumbent_q=state.incumbent_q, initial=base, tol=spec.tolerances):
        return "accepted"
    return "rejected"


def _analysis_step(state: PolicyState, ledger: BudgetLedger, proposal: Proposal,
                   analyze: Analyze | None) -> StepRecord | None:
    ids = proposal.action_ids or ()
    if ids != (QUALITY_ACTION,) or analyze is None:
        raise ValueError(f"desteklenmeyen analiz eylemi: {ids}")
    cost = state.catalog.get(QUALITY_ACTION).upper_cost
    if not ledger.fits(cost):
        return None
    reservation = ledger.reserve(cost)
    meter = ResourceMeter(device="cpu")
    with meter:
        signal = analyze()
    actual = meter.usage.budget_vector()
    ledger.settle(reservation, actual)
    state.quality = signal
    return StepRecord(step=state.step, kind="analysis", action_ids=ids, status="analysis",
                      cost=actual, rationale=proposal.rationale, incumbent_q=state.incumbent_q,
                      spent_after=dict(ledger.spent))


def _event(log: EventLog, run_id: str, record: StepRecord) -> None:
    log.append(make_event("policy.step", run_id, record.config_key or run_id, attributes={
        "step": record.step, "kind": record.kind, "status": record.status,
        "actions": ",".join(record.action_ids), "q_target": record.q_target,
        "incumbent_q": record.incumbent_q, "cache_hit": record.cache_hit,
        "gpu_seconds": record.cost.get("gpu_seconds", 0.0), "rationale": record.rationale}))


def run_policy(
    spec: PolicyRunSpec,
    policy: SelectionPolicy,
    *,
    catalog: ActionCatalog,
    evaluate: Evaluate,
    out_dir: Path,
    analyze: Analyze | None = None,
    clock: Callable[[], datetime] | None = None,
) -> PolicyRunResult:
    now = clock or (lambda: datetime.now(UTC))
    if policy.id != spec.policy_id:
        raise ValueError(f"politika {policy.id} ≠ spec {spec.policy_id}")
    if catalog.frozen_at is None or catalog_sha256(catalog) != spec.catalog_sha256:
        raise ArtifactMismatch("katalog dondurulmuş sürümle eşleşmiyor",
                               {"expected": spec.catalog_sha256})
    run_id, started = policy_run_id(spec), now()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "trace.jsonl").unlink(missing_ok=True)
    log = EventLog(out_dir / "trace.jsonl")

    initial: ExperimentConfig = initial_config(spec.family)
    base = outcome(evaluate(initial, timeout=None).metrics, spec.target)
    if not base.valid:
        raise ValueError("E0 değerlendirmesi geçersiz; politika koşusu başlatılamaz")
    state = PolicyState(spec=spec, catalog=catalog, initial=initial, incumbent_q=base.q,
                        evaluated={initial.key(): base.q})
    ledger = BudgetLedger(spec.budget)
    n_fits = stale = unaffordable = 0
    stop: StopReason | None = None
    while stop is None:
        if n_fits >= spec.max_fits:
            stop = "max_fits"
            break
        if stale >= spec.tolerances.patience:
            stop = "patience"
            break
        if policy.neighbor_based:
            pool = neighbors(initial, state.incumbent_ids, catalog, state.evaluated)
            if not pool:
                stop = "no_feasible_action"
                break
            state.candidates = [c for c in pool
                                if ledger.fits(upper_cost(c.action_ids, catalog))]
            if not state.candidates:
                stop = "budget_exhausted"
                break
        proposal = policy.propose(state)
        if proposal.is_stop:
            stop = "policy_stop"
            break
        first = catalog.get(proposal.action_ids[0])
        if first.family is ActionFamily.ANALYSIS:
            record = _analysis_step(state, ledger, proposal, analyze)
            if record is None:
                stop = "budget_exhausted"
                break
        else:
            ids = ordered(proposal.action_ids, catalog)
            if policy.neighbor_based and ids not in {c.action_ids for c in state.candidates}:
                raise ValueError(f"{policy.id} aday dışı öneri: {ids}")
            config = compose(initial, ids, catalog)
            if config.key() in state.evaluated:
                raise ValueError(f"{policy.id} değerlendirilmiş yapılandırma önerdi: {ids}")
            cost = upper_cost(ids, catalog)
            if not ledger.fits(cost):
                policy.observe(state, proposal, None)
                unaffordable += 1
                if unaffordable >= MAX_UNAFFORDABLE:
                    stop = "budget_exhausted"
                continue
            unaffordable = 0
            reservation = ledger.reserve(cost)
            ev = evaluate(config, timeout=timeout_seconds(cost))
            ledger.settle(reservation, ev.cost)
            n_fits += 1
            out = outcome(ev.metrics, spec.target)
            state.evaluated[config.key()] = out.q
            status = _status(ev, out, state, base, spec)
            if status == "accepted":
                state.incumbent_ids, state.incumbent_q = ids, out.q
                stale = 0
            elif status == "rejected":
                stale += 1
            record = StepRecord(
                step=state.step, kind="fit", action_ids=ids, config_key=config.key(),
                status=status, q_target=out.q, clean_auroc=out.clean_auroc, aupro=out.aupro,
                cost=ev.cost, cache_hit=ev.cache_hit, rationale=proposal.rationale,
                incumbent_q=state.incumbent_q, spent_after=dict(ledger.spent))
        state.history.append(record)
        policy.observe(state, proposal, record)
        _event(log, run_id, record)

    result = PolicyRunResult(
        run_id=run_id, spec=spec, started_at=started, finished_at=now(),
        initial_config_key=initial.key(), initial_q=base.q,
        initial_clean_auroc=base.clean_auroc, initial_aupro=base.aupro,
        incumbent_action_ids=state.incumbent_ids,
        incumbent_config_key=compose(initial, state.incumbent_ids, catalog).key(),
        incumbent_q=state.incumbent_q, steps=tuple(state.history), spent=dict(ledger.spent),
        n_fits=n_fits, stop_reason=stop)
    log.append(make_event("policy.finished", run_id, run_id, attributes={
        "stop_reason": stop, "n_fits": n_fits, "incumbent_q": state.incumbent_q,
        "incumbent_actions": ",".join(state.incumbent_ids)}))
    replace_bytes_atomic(out_dir / "result.json", json_bytes(result.model_dump(mode="json")))
    return result
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_runner.py -q`
Expected: PASS (7 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/policies/runner.py tests/unit/test_runner.py
git commit -m "feat(policies): ortak politika koşusu döngüsü, karar izi ve yeniden oynatma (PB-24/25)"
```

---

### Task 10: Politika kaydı, CLI ve uçtan uca doğrulama

**Files:**
- Create: `src/adapt_vision/policies/registry.py`
- Modify: `src/adapt_vision/interfaces/cli.py` (`policy-run` komutu)
- Modify: `docs/protocol.md` §4–§5, `docs/scrum/product_backlog.md`
- Test: `tests/unit/test_registry.py`, `tests/integration/test_policy_run.py`

**Interfaces:**
- Consumes: Task 1–9'daki her şey
- Produces:
  - `POLICY_IDS`
  - `build_policy(policy_id) -> SelectionPolicy`
  - `parse_budget(items) -> dict[str, float]` (cli)
  - `adapt policy-run`

- [ ] **Step 1: Write the failing tests**

<!-- file: tests/unit/test_registry.py -->
```python
import pytest

from adapt_vision.domain.policy import PolicyId
from adapt_vision.interfaces.cli import parse_budget
from adapt_vision.policies.registry import POLICY_IDS, build_policy


def test_registry_covers_every_policy_id():
    """DEC-004 §4: E0, E1, E2, B0, B1, B2, B6; B5/B3/B4 S5'te."""
    assert set(POLICY_IDS) == set(PolicyId.__args__)
    for policy_id in POLICY_IDS:
        assert build_policy(policy_id).id == policy_id
    with pytest.raises(ValueError):
        build_policy("b5")


def test_parse_budget():
    assert parse_budget(["gpu_seconds=7200", "wall_seconds=10"]) == {"gpu_seconds": 7200.0,
                                                                    "wall_seconds": 10.0}
    with pytest.raises(ValueError):
        parse_budget(["gpu_seconds"])
```

<!-- file: tests/integration/test_policy_run.py -->
```python
import json

import pytest
from typer.testing import CliRunner

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.policy import PolicyRunSpec
from adapt_vision.execution.catalog import catalog_sha256
from adapt_vision.execution.evaluator import CachedEvaluator
from adapt_vision.execution.quality_signal import quality_signal
from adapt_vision.interfaces.cli import app
from adapt_vision.policies.registry import build_policy
from adapt_vision.policies.runner import run_policy
from tests.fixtures.experiments import CATALOG, ROOT


@pytest.mark.parametrize("policy_id", ["e1", "b6", "b2"])
def test_policy_runs_end_to_end_with_shared_cache_and_replay(contents, tmp_path, policy_id):
    """needs §22 H7: ajanlardan bağımsız deney platformu; ortak önbellek ve yeniden oynatma."""
    spec = PolicyRunSpec(policy_id=policy_id, family="classic", category="bottle",
                         target="lighting", seed=0, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"wall_seconds": 1e6}, max_fits=3)
    ev = CachedEvaluator(contents, category="bottle", seed=0, cache_root=tmp_path / "cache",
                         conditions=dev_conditions(), n_bootstrap=50)

    def analyze():
        return quality_signal(contents, category="bottle", target="lighting")

    out = tmp_path / policy_id
    first = run_policy(spec, build_policy(policy_id), catalog=CATALOG, evaluate=ev, out_dir=out,
                       analyze=analyze)
    assert 1 <= first.n_fits <= 3 and first.spent["wall_seconds"] > 0
    assert (out / "result.json").is_file() and (out / "trace.jsonl").is_file()
    again = run_policy(spec, build_policy(policy_id), catalog=CATALOG, evaluate=ev, out_dir=out,
                       analyze=analyze)
    assert [s.action_ids for s in again.steps] == [s.action_ids for s in first.steps]
    assert all(s.cache_hit for s in again.steps if s.kind == "fit")


def test_policy_run_cli_e0(contents, tmp_path):
    result = CliRunner().invoke(app, [
        "policy-run", "--bundle-dir", str(contents.root), "--category", "bottle",
        "--target", "clean", "--policy", "e0", "--family", "classic",
        "--catalog", str(ROOT / "configs" / "action_catalog_v1.json"),
        "--cache-dir", str(tmp_path / "cache"), "--out", str(tmp_path / "run"),
        "--budget", "wall_seconds=1000"])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["stop_reason"] == "policy_stop" and summary["n_fits"] == 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_registry.py tests/integration/test_policy_run.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.policies.registry`

- [ ] **Step 3: Write registry and CLI**

<!-- file: src/adapt_vision/policies/registry.py -->
```python
"""Politika kimliği → uygulama (DEC-004 §4). E3 ≡ B0; E4 ≡ B5, B3 ve B4 S5'tedir."""

from __future__ import annotations

from collections.abc import Callable

from adapt_vision.domain.enums import ActionFamily
from adapt_vision.policies.base import SelectionPolicy
from adapt_vision.policies.fixed import B0_ORDER, E1_ORDER, FixedOrder, NoAdaptation
from adapt_vision.policies.random_search import RandomSearch
from adapt_vision.policies.rule import RuleBased
from adapt_vision.policies.tpe import TpeSearch

_D, _M = ActionFamily.DATA, ActionFamily.MODEL
_FACTORIES: dict[str, Callable[[], SelectionPolicy]] = {
    "e0": NoAdaptation,
    "e1": lambda: FixedOrder("e1", E1_ORDER),
    "e2": lambda: TpeSearch("e2", (_M,)),
    "b0": lambda: FixedOrder("b0", B0_ORDER),
    "b1": RandomSearch,
    "b2": lambda: TpeSearch("b2", (_D, _M)),
    "b6": RuleBased,
}
POLICY_IDS = tuple(_FACTORIES)


def build_policy(policy_id: str) -> SelectionPolicy:
    if policy_id not in _FACTORIES:
        raise ValueError(f"bilinmeyen politika: {policy_id} (geçerli: {', '.join(POLICY_IDS)})")
    return _FACTORIES[policy_id]()
```

`src/adapt_vision/interfaces/cli.py` içinde `parse_thresholds`'ın altına ekle:

```python
def parse_budget(items: list[str]) -> dict[str, float]:
    """`anahtar=değer` listesini bütçe vektörüne çevirir (needs §11.2)."""
    budget: dict[str, float] = {}
    for item in items:
        key, sep, value = item.partition("=")
        if not sep:
            raise ValueError(f"bütçe 'anahtar=değer' biçiminde olmalı: {item}")
        budget[key.strip()] = float(value)
    return budget
```

Dosyanın sonuna (freeze-catalog komutundan sonra) ekle:

```python
@app.command("policy-run")
def policy_run_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    category: Annotated[str, typer.Option(help="Kategori")],
    target: Annotated[str, typer.Option(help="clean | lighting | blur | resolution")],
    policy: Annotated[str, typer.Option(help="e0 | e1 | e2 | b0 | b1 | b2 | b6")],
    cache_dir: Annotated[Path, typer.Option(help="Ortak deney önbelleği (DEC-003 §4)")],
    out: Annotated[Path, typer.Option(help="Politika koşusu çıktı dizini")],
    catalog: Annotated[Path, typer.Option(help="Dondurulmuş katalog")] = Path(
        "configs/action_catalog_v1.json"),
    family: Annotated[str, typer.Option(help="Model ailesi")] = "patchcore",
    seed: Annotated[int, typer.Option(help="Politika/model tohumu")] = 0,
    budget: Annotated[list[str] | None, typer.Option(help="anahtar=değer (tekrarlanabilir)")] = None,
    max_fits: Annotated[int, typer.Option(help="Pahalı fit sınırı")] = 8,
    isolate: Annotated[bool, typer.Option(help="Deneyleri ayrı süreçte, zaman aşımıyla koş")] = False,
) -> None:
    """Tek politika koşusu: politika × kategori × hedef × seed (DEC-004)."""
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.data.corruptions import dev_conditions
    from adapt_vision.domain.actions import ActionCatalog
    from adapt_vision.domain.policy import PolicyRunSpec
    from adapt_vision.execution.catalog import catalog_sha256
    from adapt_vision.execution.evaluator import CachedEvaluator
    from adapt_vision.execution.quality_signal import quality_signal
    from adapt_vision.policies.registry import build_policy
    from adapt_vision.policies.runner import run_policy

    contents = open_bundle(bundle_dir)
    frozen = ActionCatalog.model_validate_json(catalog.read_text(encoding="utf-8"))
    try:
        limits = parse_budget(budget or ["gpu_seconds=7200"])
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    spec = PolicyRunSpec(policy_id=policy, family=family, category=category, target=target,
                         seed=seed, catalog_sha256=catalog_sha256(frozen), budget=limits,
                         max_fits=max_fits)
    evaluator = CachedEvaluator(contents, category=category, seed=seed, cache_root=cache_dir,
                                conditions=dev_conditions(), isolate=isolate)
    result = run_policy(spec, build_policy(policy), catalog=frozen, evaluate=evaluator,
                        out_dir=out, analyze=lambda: quality_signal(
                            contents, category=category, target=spec.target))
    typer.echo(json.dumps({
        "run_id": result.run_id, "stop_reason": result.stop_reason, "n_fits": result.n_fits,
        "initial_q": result.initial_q, "incumbent_q": result.incumbent_q,
        "incumbent_actions": list(result.incumbent_action_ids), "spent": result.spent},
        indent=2, ensure_ascii=False))
```

- [ ] **Step 4: Run tests and the full suite**

Run: `uv run pytest tests/unit/test_registry.py tests/integration/test_policy_run.py -q && uv run pytest -q && uv run ruff check .`
Expected: PASS; ruff temiz.

- [ ] **Step 5: Update protocol and backlog**

- `docs/protocol.md` §4 tablosuna ekle:
  - `| Kalite sinyali | Göreli drift (hedef ↔ temiz dev) | DEC-004 §1 |`
  - `| Hedef skoru Q | Q(clean) temiz AUROC; Q(tür) s1–s2 ortalaması | DEC-004 §2 |`
- `docs/protocol.md` §5 (Deney matrisi) altına ekle: "Baseline politikalarının tanımları ve politika koşusu kuralları: [DEC-004](decisions/DEC-004-policy-run-protocol.md)."
- `docs/scrum/product_backlog.md`: PB-24 ve PB-25 durumunu `done` yap.

- [ ] **Step 6: Commit**

```bash
git add src/adapt_vision/policies/registry.py src/adapt_vision/interfaces/cli.py tests/unit/test_registry.py tests/integration/test_policy_run.py docs/protocol.md docs/scrum/product_backlog.md
git commit -m "feat(cli): policy-run komutu ve politika kaydı; uçtan uca doğrulama (PB-24/25)"
```

---

## Self-Review

**1. Kapsam (DEC-004 ve PB-24/25):**

| Gereksinim | Task |
|---|---|
| Bütçe vektörü, rezerv, uzlaştırma (needs §11.2) | 2 |
| Ortak önbellek, sanal maliyet (needs §11.4, DEC-003 §4) | 4 |
| Zaman aşımı ve izole koşu (DEC-004 §3) | 4 |
| Kopmada devam: yeniden oynatma (DEC-004 §3) | 4 (başarısızın önbelleği), 9 (test) |
| Göreli kalite sinyali (DEC-004 §1) | 3 |
| Q ve kabul kapısı (DEC-004 §2–3) | 5 |
| Aday kuralı (DEC-004 §3) | 5 |
| Durma koşulları (needs §11.4) | 9 |
| E0, E1, B0, B1 | 6 |
| E2, B2 (TPE; needs §12.1 karma katalog) | 7 |
| B6 (kural; kalite sinyali) | 8 |
| Karar izi (needs §10.1 "her karar kaydedilir") | 9 |
| CLI | 10 |

**2. Yer tutucu taraması:** TBD/TODO yok. Her kod adımı dosyanın tam içeriğini veriyor. Yalnız var olan dosyalara (`contracts.py`, `cli.py`, `pyproject.toml`) eklemeler parça hâlinde, eklenecekleri yerle birlikte yazıldı.

**3. Tip tutarlılığı:**
- `Candidate.action_ids` ↔ `Proposal.action_ids` ↔ `StepRecord.action_ids`: hepsi katalog sıralı `tuple[str, ...]`.
- `Evaluation.cost` → `BudgetLedger.settle(actual)`.
- `upper_cost` → `BudgetLedger.fits/reserve`.
- `outcome(...).q` → `PolicyState.evaluated[key]` → `TpeSearch` değerleri.
- `QUALITY_ACTION` aynı dizgiyle iki yerde: `rule.py` ve `runner.py`.
