# Sprint 3 — EfficientAD, Metrik Altyapısı, Bozulma Düzeneği ve Eylem Kataloğu Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Plan şunları ekler:
- PatchCore'un yanına ikinci model ailesi (EfficientAD) ve klasik bir referans;
- tam metrik altyapısı: AUPRC, eşikli metrikler, pixel-AUROC, AUPRO ve grup bootstrap;
- kaynak ölçer;
- kontrollü bozulma düzeneği;
- kalite profili ve drift;
- dondurulabilir eylem kataloğu.

Pilot maliyet ölçümüyle deney matrisinin fizibilitesi ve katalog/bütçe/tolerans kararı (DEC-003) verilir.

**Architecture:** Sprint 2'nin `data/`, `vision/`, `evaluation/`, `analysis/` ve `execution/` katmanları genişler.
- Tek bir deney koşucusu (`execution/experiment.py`) her deneyi aynı biçimde yürütür:
  1. ön işleme;
  2. `train` üzerinde fit;
  3. `dev_search` üzerinde temiz ve dev-bozulma koşullarında değerlendirme;
  4. metrik, kalite profili ve drift hesabı;
  5. `ResourceMeter` ile maliyet.
- Eylem kataloğu sözleşmesi `domain/actions.py`'da, katalog içeriği ve eylem uygulama kuralları `execution/catalog.py`'da tanımlanır.
- Pilot (`execution/pilot.py`) katalogdaki her pahalı eylemi bir kez koşar. Fizibilite tahmini `evaluation/feasibility.py` ile yapılır.
- GPU koşuları Colab'da `notebooks/colab_sprint3.ipynb` ile yapılır.

**Tech Stack:** Python 3.12, Pydantic 2, NumPy, Pandas, Pillow, SciPy (`ndimage`, `stats`), PyArrow; `vision` extra: torch, torchvision, anomalib 2.7.0. Test referansı scikit-learn (dev).

**Spec:** `docs/superpowers/specs/2026-11-10-adapt-vision-design.md` · Gereksinimler: `needs.md` (§6.1–6.2, §7, §11, §12, §13) · Protokol: `docs/protocol.md` · Kararlar: `docs/decisions/`

## Global Constraints

- **Önceki kurallar:** Sprint 1–2 Global Constraints aynen geçerli. Domain modelleri `extra="forbid"`, `frozen=True` ve UTC kullanır. Ham alan değiştirilmez. Final test kimlikleri türev dosyalara yazılmaz.
- **Okunan veri:** Yalnız `train` ve `dev_search` okunur. `dev_confirm` bu sprintte hiçbir koşuda okunmaz (needs §12.4).
- **Görülmemiş şiddet:** Şiddet 3 (`CorruptionRole.HELDOUT`) geliştirmede kullanılamaz; `require_dev` bunu `SplitViolation` ile engeller (needs §12.2).
- **Eşik seçimi:** Eşik yalnız temiz `dev_search` üzerinde (max-F1) seçilir ve bozulmuş koşullara aynen uygulanır. Testte eşik araması yapılmaz (needs §7.2).
- **Bootstrap:** Kareler değil gruplar (`SplitAssignment.group_id`) yeniden örneklenir (needs §13).
- **Başarısız işler:** Maliyete dahildir. `ResourceMeter` hata durumunda da `ResourceUsage(failed=True)` kaydeder (needs §11.4).
- **Bütçe:** Bütçe vektörü anahtarları needs §11.2'deki gibidir: `gpu_seconds, cpu_seconds, llm_input_tokens, llm_output_tokens, wall_seconds, storage_bytes, annotation_minutes`. Kaynaklar tek birime çevrilip toplanmaz.
- **Katalog:** Katalog içeriği sonuç görülmeden yazılır. Pilot yalnız `upper_cost` alanlarını doldurur ve kataloğu dondurur (DEC-003).
- **Domain bağımsızlığı:** `domain/` iç paketlere bağımlı değildir. Hash hesabı `execution/catalog.py` içinde yapılır.
- **JSON çıktısı:** `json_bytes(allow_nan=False)` kullanılır. JSON'a giden sayılar Python `float`/`int`/`None` olmalıdır; NumPy skalerleri ve NaN dönüştürülür.
- **Komut ortamı:** Her komuttan önce `export UV_PROJECT_ENVIRONMENT="C:/Users/cansu/.venvs/adapt-vision" VIRTUAL_ENV=` çalıştırılır, ardından `uv run ...` kullanılır.
- **Task sonu:** Her task'ın sonunda `uv run ruff check .` ve `uv run pytest -q` çalıştırılır.
- **Katman yönü:** `execution` → `evaluation.metrics/pixel/bootstrap` importu, Sprint 2'deki `baseline.py` ile aynı istisnadır. Bunlar saf metrik fonksiyonlarıdır. `evaluation.final` yasağı korunur (Task 11'de spec §2'ye not düşülür).

## Dosya haritası

| Dosya | Sorumluluk |
|---|---|
| `domain/resources.py` | `ResourceUsage`, `BUDGET_KEYS`, `total_usage` |
| `execution/resources.py` | `ResourceMeter` (duvar/CPU/GPU saniyesi, tepe VRAM, depolama, token) |
| `evaluation/metrics.py` (değişir) | `validate_scores` (public), `average_precision`, `threshold_metrics` |
| `evaluation/pixel.py` | `to_eval_resolution`, `pixel_auroc`, `pro_curve`, `aupro` |
| `evaluation/bootstrap.py` | `group_bootstrap`, `macro_group_bootstrap`, `BootstrapCI` |
| `data/corruptions.py` | Bozulma kataloğu v1, `apply_corruption`, `require_dev`, `corruption_run` |
| `data/quality.py` | `laplacian_variance`, `gray_quality`, `image_quality`, `QUALITY_FEATURES` |
| `data/validate.py` (değişir) | Ölçümleri `data/quality.py`'den alır (çıktı aynı) |
| `analysis/quality_profile.py` | `quality_table`, `quality_profile` |
| `analysis/drift.py` | `holm`, `drift_summary`, `pca_features`, `DriftConfig`, `DriftReport` |
| `vision/common.py` | `seed_everything`, `resolve_device`, `padded_batches`, ImageNet sabitleri |
| `vision/patchcore.py` (değişir) | `vision/common.py`'yi kullanır (davranış aynı) |
| `vision/base.py` (değişir) | `FitReport` genelleşir, protokole `localizes` eklenir |
| `vision/embedding.py` | Sabit encoder (ResNet-18) embedding'i |
| `vision/efficientad.py` | EfficientAD adapter'ı (kendi eğitim döngüsü, train içi quantile) |
| `vision/classic.py` | Klasik referans (sabit özellik + Mahalanobis) |
| `domain/vision.py` (değişir) | `ModelFamily`'ye `"classic"` eklenir |
| `data/preprocess.py` | D eylemleri: ışık normalizasyonu ve train augmentasyonu |
| `domain/enums.py` (değişir) | `ActionFamily` |
| `domain/actions.py` | `ActionSpec`, `ActionCatalog` |
| `execution/catalog.py` | `ExperimentConfig`, katalog v1, `apply_action`, `with_upper_costs`, `freeze`, `catalog_sha256` |
| `execution/experiment.py` | `run_experiment`, `run_or_resume`, `ModelAssets`, `image_files` |
| `execution/pilot.py` | `pilot_plan`, `run_pilot`, `upper_costs_from_pilot`, `freeze_from_pilot` |
| `evaluation/feasibility.py` | `MatrixSpec`, `estimate_matrix` |
| `interfaces/cli.py` (değişir) | `experiment`, `feasibility`, `freeze-catalog` komutları |
| `scripts/colab_common.py` | Notebook'ların ortak kurulum ve paket hücreleri |
| `scripts/make_colab_sprint3.py` | `notebooks/colab_sprint3.ipynb` üretici |
| `docs/decisions/ADR-010-efficientad-training.md` | EfficientAD eğitim kararları |
| `docs/decisions/DEC-003-catalog-budget-tolerances.md` | Pilot sonrası katalog, bütçe ve tolerans kararı |

---

### Task 1: Kaynak kullanımı sözleşmesi ve kaynak ölçer (PB-20)

**Files:**
- Create: `src/adapt_vision/domain/resources.py`, `src/adapt_vision/execution/resources.py`
- Modify: `src/adapt_vision/contracts.py` (dışa aktarılan modele `resource_usage`)
- Test: `tests/unit/test_resources.py`
- Generated: `schemas/resource_usage.schema.json`

**Interfaces:**
- Produces: `BUDGET_KEYS: tuple[str, ...]`, `ResourceUsage(device, gpu_seconds, cpu_seconds, llm_input_tokens, llm_output_tokens, wall_seconds, storage_bytes, annotation_minutes, peak_vram_bytes, failed)`, `ResourceUsage.budget_vector() -> dict[str, float]`, `total_usage(Iterable[ResourceUsage]) -> ResourceUsage`, `ResourceMeter(*, device: str, storage_dir: Path | None, clock, cpu_clock)` (bağlam yöneticisi; çıkışta `.usage`), `ResourceMeter.add_tokens(input_tokens, output_tokens)`, `dir_bytes(path) -> int`.

- [ ] **Step 1: Write the failing test** — `tests/unit/test_resources.py`

```python
import pytest
from pydantic import ValidationError

from adapt_vision.domain.resources import BUDGET_KEYS, ResourceUsage, total_usage
from adapt_vision.execution import resources
from adapt_vision.execution.resources import ResourceMeter


class FakeClock:
    def __init__(self, *values: float) -> None:
        self.values = list(values)

    def __call__(self) -> float:
        return self.values.pop(0)


def test_budget_vector_has_exactly_the_needs_keys():
    """needs §11.2: bütçe vektörü anahtarları."""
    usage = ResourceUsage(device="cpu", cpu_seconds=2.5)
    assert tuple(usage.budget_vector()) == BUDGET_KEYS
    assert usage.budget_vector()["cpu_seconds"] == 2.5
    with pytest.raises(ValidationError):
        ResourceUsage(device="cpu", gpu_seconds=-1.0)


def test_total_usage_sums_and_keeps_failures_and_peak():
    a = ResourceUsage(device="cpu", cpu_seconds=1.0, wall_seconds=2.0, llm_input_tokens=10)
    b = ResourceUsage(device="cuda", gpu_seconds=3.0, wall_seconds=3.0, peak_vram_bytes=100,
                      failed=True)
    c = ResourceUsage(device="cuda", gpu_seconds=1.0, peak_vram_bytes=250)
    total = total_usage([a, b, c])
    assert total.device == "cuda" and total.failed
    assert total.gpu_seconds == 4.0 and total.wall_seconds == 5.0
    assert total.llm_input_tokens == 10 and total.peak_vram_bytes == 250
    with pytest.raises(ValueError):
        total_usage([])


def test_cpu_meter_measures_wall_cpu_tokens_and_storage(tmp_path):
    meter = ResourceMeter(device="cpu", storage_dir=tmp_path, clock=FakeClock(10.0, 14.5),
                          cpu_clock=FakeClock(1.0, 3.0))
    with meter:
        (tmp_path / "out.bin").write_bytes(b"x" * 1234)
        meter.add_tokens(100, 20)
    u = meter.usage
    assert u.wall_seconds == 4.5 and u.cpu_seconds == 2.0 and u.gpu_seconds == 0.0
    assert u.storage_bytes == 1234 and u.llm_input_tokens == 100 and u.llm_output_tokens == 20
    assert u.peak_vram_bytes is None and not u.failed


def test_failed_job_is_still_charged():
    """needs §11.4: başarısız işler gerçek maliyete dahildir."""
    meter = ResourceMeter(device="cpu", clock=FakeClock(0.0, 7.0), cpu_clock=FakeClock(0.0, 1.0))
    with pytest.raises(RuntimeError), meter:
        raise RuntimeError("fit çöktü")
    assert meter.usage.failed and meter.usage.wall_seconds == 7.0


def test_cuda_meter_reports_gpu_seconds_and_peak_vram(monkeypatch):
    calls = []
    monkeypatch.setattr(resources, "_cuda_sync", lambda: calls.append("sync"))
    monkeypatch.setattr(resources, "_cuda_reset_peak", lambda: calls.append("reset"))
    monkeypatch.setattr(resources, "_cuda_peak", lambda: 2048)
    meter = ResourceMeter(device="cuda", clock=FakeClock(0.0, 5.0), cpu_clock=FakeClock(0.0, 0.5))
    with meter:
        pass
    assert meter.usage.gpu_seconds == 5.0 and meter.usage.cpu_seconds == 0.5
    assert meter.usage.peak_vram_bytes == 2048 and calls == ["sync", "reset", "sync"]


def test_meter_rejects_unknown_device_and_negative_tokens():
    with pytest.raises(ValueError):
        ResourceMeter(device="tpu")
    meter = ResourceMeter(device="cpu")
    with pytest.raises(ValueError):
        meter.add_tokens(-1, 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_resources.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'adapt_vision.domain.resources'`

- [ ] **Step 3: Write `src/adapt_vision/domain/resources.py`**

```python
"""Kaynak kullanımı sözleşmesi (needs §11.2 bütçe vektörü, §13 'Kaynak', FR-12)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Literal

from pydantic import NonNegativeFloat, NonNegativeInt

from adapt_vision.domain.base import DomainModel

BUDGET_KEYS = (
    "gpu_seconds", "cpu_seconds", "llm_input_tokens", "llm_output_tokens",
    "wall_seconds", "storage_bytes", "annotation_minutes",
)


class ResourceUsage(DomainModel):
    """Bir işin gerçek tüketimi. Kaynaklar aynı birime çevrilip toplanmaz (needs §11.2)."""

    device: Literal["cpu", "cuda"]
    gpu_seconds: NonNegativeFloat = 0.0
    cpu_seconds: NonNegativeFloat = 0.0
    llm_input_tokens: NonNegativeInt = 0
    llm_output_tokens: NonNegativeInt = 0
    wall_seconds: NonNegativeFloat = 0.0
    storage_bytes: NonNegativeInt = 0
    annotation_minutes: NonNegativeFloat = 0.0
    peak_vram_bytes: NonNegativeInt | None = None
    failed: bool = False

    def budget_vector(self) -> dict[str, float]:
        return {key: float(getattr(self, key)) for key in BUDGET_KEYS}


def total_usage(usages: Iterable[ResourceUsage]) -> ResourceUsage:
    """Başarısız işler dahil toplam (needs §11.4); VRAM için tepe değer alınır."""
    items = list(usages)
    if not items:
        raise ValueError("en az bir kullanım kaydı gerekli")
    sums = {key: sum(getattr(u, key) for u in items) for key in BUDGET_KEYS}
    peaks = [u.peak_vram_bytes for u in items if u.peak_vram_bytes is not None]
    return ResourceUsage(
        device="cuda" if any(u.device == "cuda" for u in items) else "cpu",
        peak_vram_bytes=max(peaks) if peaks else None,
        failed=any(u.failed for u in items),
        **sums,
    )
```

- [ ] **Step 4: Write `src/adapt_vision/execution/resources.py`**

```python
"""Kaynak ölçer (needs §11.2, §13, FR-12).

CPU ve GPU ayrı raporlanır (Sprint 2 retro aksiyonu 3). `gpu_seconds`, CUDA cihazında koşan bir
bloğun duvar süresidir (Colab'da GPU işe özeldir). Hata durumunda da kullanım kaydedilir:
başarısız işler maliyete dahildir (needs §11.4). torch yalnız CUDA ölçümünde içe aktarılır.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from types import TracebackType

from adapt_vision.domain.resources import ResourceUsage


def dir_bytes(path: Path | None) -> int:
    if path is None or not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def _cuda_sync() -> None:
    import torch

    torch.cuda.synchronize()


def _cuda_reset_peak() -> None:
    import torch

    torch.cuda.reset_peak_memory_stats()


def _cuda_peak() -> int:
    import torch

    return int(torch.cuda.max_memory_allocated())


class ResourceMeter:
    def __init__(
        self,
        *,
        device: str,
        storage_dir: Path | None = None,
        clock: Callable[[], float] = time.perf_counter,
        cpu_clock: Callable[[], float] = time.process_time,
    ) -> None:
        if device not in ("cpu", "cuda"):
            raise ValueError(f"desteklenmeyen cihaz: {device}")
        self.device = device
        self.storage_dir = storage_dir
        self._clock, self._cpu_clock = clock, cpu_clock
        self._tokens = [0, 0]
        self.usage: ResourceUsage | None = None

    def add_tokens(self, input_tokens: int, output_tokens: int) -> None:
        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("token sayısı negatif olamaz")
        self._tokens[0] += input_tokens
        self._tokens[1] += output_tokens

    def __enter__(self) -> ResourceMeter:
        if self.device == "cuda":
            _cuda_sync()
            _cuda_reset_peak()
        self._storage0 = dir_bytes(self.storage_dir)
        self._wall0, self._cpu0 = self._clock(), self._cpu_clock()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        cuda = self.device == "cuda"
        if cuda:
            _cuda_sync()
        wall = max(0.0, self._clock() - self._wall0)
        self.usage = ResourceUsage(
            device="cuda" if cuda else "cpu",
            gpu_seconds=wall if cuda else 0.0,
            cpu_seconds=max(0.0, self._cpu_clock() - self._cpu0),
            llm_input_tokens=self._tokens[0],
            llm_output_tokens=self._tokens[1],
            wall_seconds=wall,
            storage_bytes=max(0, dir_bytes(self.storage_dir) - self._storage0),
            peak_vram_bytes=_cuda_peak() if cuda else None,
            failed=exc_type is not None,
        )
```

- [ ] **Step 5: Register the contract** — `src/adapt_vision/contracts.py`

Import satırlarına `from adapt_vision.domain.resources import ResourceUsage` ekle. `EXPORTED_MODELS` sözlüğüne `"resource_usage": ResourceUsage,` satırını ekle.

Run: `uv run python scripts/export_schemas.py`
Expected: çıktıda `schemas\resource_usage.schema.json` görünür.

- [ ] **Step 6: Run tests**

Run: `uv run pytest tests/unit/test_resources.py tests/contracts -q && uv run ruff check .`
Expected: PASS, `All checks passed!`

- [ ] **Step 7: Commit**

```bash
git add src/adapt_vision/domain/resources.py src/adapt_vision/execution/resources.py src/adapt_vision/contracts.py schemas/resource_usage.schema.json tests/unit/test_resources.py
git commit -m "feat(execution): kaynak ölçer ve ResourceUsage sözleşmesi (PB-20)"
```

---

### Task 2: Görüntü ve piksel metrikleri (PB-19, birinci kısım)

**Files:**
- Modify: `src/adapt_vision/evaluation/metrics.py`
- Create: `src/adapt_vision/evaluation/pixel.py`
- Modify: `pyproject.toml`, `uv.lock` (`scipy` çekirdek, `scikit-learn` dev bağımlılığı)
- Modify: `docs/protocol.md` (metrik uygulama ayrıntıları)
- Test: `tests/unit/test_metrics.py` (ekleme), `tests/unit/test_pixel_metrics.py`

**Interfaces:**
- Produces: `validate_scores(labels, scores) -> tuple[np.ndarray, np.ndarray]` (eski `_validate`), `average_precision(labels, scores) -> float`, `threshold_metrics(labels, scores, threshold) -> dict` (`tp, fp, tn, fn, precision, recall, f1, fpr, threshold`), `EVAL_SIDE = 256`, `AUPRO_FPR_LIMIT = 0.3`, `to_eval_resolution(arr, *, nearest, side=EVAL_SIDE) -> np.ndarray`, `pixel_auroc(maps, masks) -> float`, `pro_curve(maps, masks, thresholds) -> tuple[np.ndarray, np.ndarray]`, `aupro(maps, masks, *, fpr_limit=0.3, n_thresholds=1000) -> float`.

- [ ] **Step 1: Add dependencies**

Run:
```bash
uv add "scipy>=1.13"
uv add --dev "scikit-learn>=1.5"
```
Expected: `pyproject.toml` `dependencies` listesine `scipy>=1.13`, `dev` grubuna `scikit-learn>=1.5` eklenir; `uv.lock` güncellenir.

- [ ] **Step 2: Write the failing tests**

`tests/unit/test_metrics.py` dosyasının import satırını şöyle güncelle ve sonuna ekle:

```python
from adapt_vision.evaluation.metrics import (
    average_precision,
    confusion_at,
    image_auroc,
    threshold_max_f1,
    threshold_metrics,
)


def test_average_precision_matches_hand_computed_and_sklearn():
    """needs §13: AUPRC (adım fonksiyonlu AP)."""
    y = [1, 0, 1, 0, 1]
    s = [0.9, 0.8, 0.7, 0.3, 0.2]
    # sıra: 1 (P=1, R=1/3), 0, 1 (P=2/3, R=2/3), 0, 1 (P=3/5, R=1)
    expected = (1 / 3) * 1 + (1 / 3) * (2 / 3) + (1 / 3) * (3 / 5)
    assert average_precision(y, s) == pytest.approx(expected)
    sk = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(0)
    yy = rng.integers(0, 2, 200)
    ss = rng.random(200).round(2)  # eşit skorlar dahil
    assert average_precision(yy, ss) == pytest.approx(sk.average_precision_score(yy, ss), abs=1e-12)
    with pytest.raises(ValueError):
        average_precision([0, 0], [0.1, 0.2])


def test_threshold_metrics_reports_counts_and_rates():
    """needs §13: eşikli karar metrikleri örnek sayılarıyla."""
    m = threshold_metrics([1, 1, 0, 0], [0.9, 0.2, 0.8, 0.1], threshold=0.5)
    assert (m["tp"], m["fp"], m["tn"], m["fn"]) == (1, 1, 1, 1)
    assert m["precision"] == 0.5 and m["recall"] == 0.5 and m["f1"] == 0.5 and m["fpr"] == 0.5
    none = threshold_metrics([0, 0], [0.1, 0.2], threshold=0.9)
    assert none["precision"] is None and none["recall"] is None and none["f1"] is None
    assert none["fpr"] == 0.0 and none["threshold"] == 0.9
```

(Dosyada `numpy as np` ve `pytest` importları yoksa ekle; mevcut `_validate` kullanan test yoktur.)

`tests/unit/test_pixel_metrics.py`:

```python
import numpy as np
import pytest

from adapt_vision.evaluation.metrics import image_auroc
from adapt_vision.evaluation.pixel import aupro, pixel_auroc, pro_curve, to_eval_resolution


def test_aupro_hand_computed_case():
    """needs §13 / protokol §3: AUPRO, FPR ∈ [0, 0,30], fpr_limit'e normalize."""
    maps = [np.array([[0.9, 0.1, 0.5, 0.0]])]
    masks = [np.array([[1, 1, 0, 0]])]
    # FPR=0'da PRO=0,5; 0,30'a kadar 0,5 sabit → normalize alan 0,5
    assert aupro(maps, masks) == pytest.approx(0.5)


def test_aupro_extremes():
    mask = np.zeros((8, 8), dtype=np.uint8)
    mask[2:5, 2:5] = 1
    assert aupro([mask.astype(float)], [mask]) == pytest.approx(1.0)
    assert aupro([1.0 - mask], [mask]) == pytest.approx(0.0)


def test_pro_averages_over_regions_with_eight_connectivity():
    """Bölge başına ortalama (piksel recall değil); çapraz komşular aynı bölgedir."""
    mask = np.zeros((3, 4), dtype=np.uint8)
    mask[0, 0] = mask[1, 1] = 1  # 8-komşulukla tek bölge
    mask[0, 3] = 1               # ayrı bölge
    amap = np.zeros((3, 4))
    amap[0, 0] = 1.0
    fpr, pro = pro_curve([amap], [mask], np.array([1.0]))
    assert fpr.tolist() == [0.0] and pro.tolist() == pytest.approx([0.25])  # (1/2 + 0) / 2


def test_pixel_auroc_equals_flattened_auroc():
    rng = np.random.default_rng(0)
    maps = [rng.random((6, 5)), rng.random((4, 4))]
    masks = [rng.random((6, 5)) > 0.7, rng.random((4, 4)) > 0.7]
    flat_s = np.concatenate([m.ravel() for m in maps])
    flat_y = np.concatenate([k.ravel() for k in masks]).astype(int)
    assert pixel_auroc(maps, masks) == pytest.approx(image_auroc(flat_y, flat_s))


def test_eval_resolution_keeps_aspect_and_binary_masks():
    mask = np.zeros((1000, 500), dtype=np.float32)
    mask[100:300, 50:150] = 1.0
    small = to_eval_resolution(mask, nearest=True)
    assert small.shape == (256, 128) and set(np.unique(small).tolist()) <= {0.0, 1.0}
    assert to_eval_resolution(np.random.default_rng(0).random((64, 64)), nearest=False).shape == (256, 256)


def test_pixel_metrics_validate_inputs():
    with pytest.raises(ValueError):
        aupro([np.zeros((2, 2))], [np.zeros((2, 3))])
    with pytest.raises(ValueError):
        aupro([np.zeros((2, 2))], [np.zeros((2, 2))])  # kusur bölgesi yok
    with pytest.raises(ValueError):
        aupro([np.zeros((2, 2))], [np.ones((2, 2))], fpr_limit=0.0)
    with pytest.raises(ValueError):
        pixel_auroc([], [])
    with pytest.raises(ValueError):
        pixel_auroc([np.full((2, 2), np.nan)], [np.eye(2)])
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_metrics.py tests/unit/test_pixel_metrics.py -q`
Expected: FAIL — `ImportError: cannot import name 'average_precision'` / `No module named 'adapt_vision.evaluation.pixel'`

- [ ] **Step 4: Update `src/adapt_vision/evaluation/metrics.py`**

`_validate` fonksiyonunu `validate_scores` olarak yeniden adlandır (dosyadaki üç çağrı dahil). Dosyanın sonuna ekle:

```python
def average_precision(labels: ArrayLike, scores: ArrayLike) -> float:
    """AUPRC: adım fonksiyonlu ortalama kesinlik (eşit skorlar tek eşik sayılır)."""
    y, s = validate_scores(labels, scores)
    n_pos = int(y.sum())
    if n_pos == 0:
        raise ValueError("AUPRC pozitif örnek olmadan tanımsız")
    order = np.argsort(-s, kind="mergesort")
    y_sorted, s_sorted = y[order], s[order]
    last = np.r_[np.flatnonzero(np.diff(s_sorted)), len(s_sorted) - 1]
    tps = np.cumsum(y_sorted)[last]
    precision = tps / (last + 1)
    recall = tps / n_pos
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def threshold_metrics(labels: ArrayLike, scores: ArrayLike, threshold: float) -> dict[str, Any]:
    """Sabit eşikte precision/recall/F1/FPR; tanımsız oranlar None (needs §13)."""
    c = confusion_at(labels, scores, threshold)
    tp, fp, tn, fn = c["tp"], c["fp"], c["tn"], c["fn"]

    def ratio(num: int, den: int) -> float | None:
        return num / den if den else None

    return {**c, "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
            "f1": ratio(2 * tp, 2 * tp + fp + fn), "fpr": ratio(fp, fp + tn),
            "threshold": float(threshold)}
```

Dosyanın başına `from typing import Any` ekle.

- [ ] **Step 5: Write `src/adapt_vision/evaluation/pixel.py`**

```python
"""Piksel düzeyi lokalizasyon metrikleri (needs §13): pixel-AUROC ve AUPRO.

Haritalar ve maskeler önce sabit değerlendirme çözünürlüğüne (`EVAL_SIDE`, uzun kenar) indirilir:
harita bilinear, maske nearest ile. Böylece iki model ailesi aynı ölçekte karşılaştırılır.
AUPRO, bağlı bileşen (8-komşuluk) başına kapsanan piksel oranının ortalamasıdır. FPR ∈
[0, fpr_limit] aralığında integre edilip fpr_limit'e bölünür (protokol §3: 0,30).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from PIL import Image
from scipy import ndimage

from adapt_vision.evaluation.metrics import image_auroc

EVAL_SIDE = 256
AUPRO_FPR_LIMIT = 0.3
_EIGHT_CONNECTED = np.ones((3, 3), dtype=bool)


def to_eval_resolution(arr: np.ndarray, *, nearest: bool, side: int = EVAL_SIDE) -> np.ndarray:
    h, w = arr.shape
    scale = side / max(h, w)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    resample = Image.Resampling.NEAREST if nearest else Image.Resampling.BILINEAR
    img = Image.fromarray(np.asarray(arr, dtype=np.float32), mode="F")
    return np.asarray(img.resize(size, resample))


def _pairs(
    maps: Sequence[np.ndarray], masks: Sequence[np.ndarray]
) -> list[tuple[np.ndarray, np.ndarray]]:
    if len(maps) != len(masks) or len(maps) == 0:
        raise ValueError("maps ve masks aynı uzunlukta, boş olmayan diziler olmalı")
    pairs = []
    for amap, mask in zip(maps, masks, strict=True):
        m = np.asarray(amap, dtype=np.float64)
        k = np.asarray(mask) > 0
        if m.ndim != 2 or m.shape != k.shape:
            raise ValueError("harita ve maske aynı (H, W) boyutunda olmalı")
        if not np.isfinite(m).all():
            raise ValueError("harita sonlu olmalı")
        pairs.append((m, k))
    return pairs


def pixel_auroc(maps: Sequence[np.ndarray], masks: Sequence[np.ndarray]) -> float:
    pairs = _pairs(maps, masks)
    scores = np.concatenate([m.ravel() for m, _ in pairs])
    labels = np.concatenate([k.ravel() for _, k in pairs]).astype(int)
    return image_auroc(labels, scores)


def pro_curve(
    maps: Sequence[np.ndarray], masks: Sequence[np.ndarray], thresholds: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Her eşik için (FPR, PRO). Skor >= eşik pozitif sayılır."""
    pairs = _pairs(maps, masks)
    normal = np.sort(np.concatenate([m[~k] for m, k in pairs]))
    if normal.size == 0:
        raise ValueError("FPR için normal piksel gerekli")
    regions = []
    for m, k in pairs:
        labeled, n = ndimage.label(k, structure=_EIGHT_CONNECTED)
        regions += [np.sort(m[labeled == i]) for i in range(1, n + 1)]
    if not regions:
        raise ValueError("AUPRO için en az bir kusur bölgesi gerekli")
    t = np.asarray(thresholds, dtype=np.float64)
    fpr = 1.0 - np.searchsorted(normal, t, side="left") / normal.size
    pro = np.mean([1.0 - np.searchsorted(r, t, side="left") / r.size for r in regions], axis=0)
    return fpr, pro


def _area_up_to(x: np.ndarray, y: np.ndarray, limit: float) -> float:
    """x artan; [0, limit] aralığında trapez alanı, sınırda doğrusal ara değer."""
    keep = x <= limit
    xs, ys = x[keep], y[keep]
    if xs[-1] < limit:
        nxt = int(np.argmax(x > limit))
        x0, y0, x1, y1 = xs[-1], ys[-1], x[nxt], y[nxt]
        xs = np.r_[xs, limit]
        ys = np.r_[ys, y0 + (y1 - y0) * (limit - x0) / (x1 - x0)]
    return float(np.trapezoid(ys, xs))


def aupro(
    maps: Sequence[np.ndarray],
    masks: Sequence[np.ndarray],
    *,
    fpr_limit: float = AUPRO_FPR_LIMIT,
    n_thresholds: int = 1000,
) -> float:
    if not 0.0 < fpr_limit <= 1.0:
        raise ValueError("fpr_limit (0, 1] aralığında olmalı")
    pairs = _pairs(maps, masks)
    normal = np.concatenate([m[~k] for m, k in pairs])
    anomalous = np.concatenate([m[k] for m, k in pairs])
    if normal.size == 0 or anomalous.size == 0:
        raise ValueError("AUPRO için normal ve kusurlu piksel gerekli")
    grid = np.linspace(0.0, 1.0, n_thresholds)
    thresholds = np.unique(np.concatenate([
        np.quantile(normal, 1.0 - grid * fpr_limit),
        np.quantile(anomalous, grid),
        [-np.inf, np.inf],
    ]))[::-1]  # azalan eşik → artan FPR ve PRO
    fpr, pro = pro_curve([m for m, _ in pairs], [k for _, k in pairs], thresholds)
    return _area_up_to(fpr, pro, fpr_limit) / fpr_limit
```

- [ ] **Step 6: Run tests**

Run: `uv run pytest tests/unit/test_metrics.py tests/unit/test_pixel_metrics.py -q && uv run pytest -q && uv run ruff check .`
Expected: PASS; tüm test takımı yeşil.

- [ ] **Step 7: Document in `docs/protocol.md`**

§3'teki "Koruma ölçütleri" satırının altına ekle:

```markdown
- **Uygulama ayrıntıları (Sprint 3):**
  - Piksel metrikleri, uzun kenarı 256 olan değerlendirme çözünürlüğünde hesaplanır (`evaluation/pixel.py`, `EVAL_SIDE`). Harita bilinear, maske nearest ile küçültülür.
  - AUPRO'da kusur bölgeleri 8-komşulukla belirlenir. Eğri FPR 0,30'a kadar integre edilir ve 0,30'a bölünür.
  - Maskesi olmayan kusurlu görüntüler piksel metriklerine girmez; sayıları raporlanır.
- **AUPRC:** adım fonksiyonlu ortalama kesinlik. Prevalans (pozitif/negatif sayısı) yanında verilir.
- **Güven aralığı:** `group_bootstrap_v1`. Tekrar grubu düzeyinde 2000 yeniden örneklem alınır; yüzdelik %95 aralık raporlanır. Tek sınıflı yeniden örneklemler atlanır ve sayısı raporlanır.
```

- [ ] **Step 8: Commit**

```bash
git add pyproject.toml uv.lock src/adapt_vision/evaluation tests/unit/test_metrics.py tests/unit/test_pixel_metrics.py docs/protocol.md
git commit -m "feat(evaluation): AUPRC, eşikli metrikler, pixel-AUROC ve AUPRO (PB-19)"
```

---

### Task 3: Grup düzeyi bootstrap (PB-19, ikinci kısım)

**Files:**
- Create: `src/adapt_vision/evaluation/bootstrap.py`
- Test: `tests/unit/test_bootstrap.py`

**Interfaces:**
- Consumes: `validate_scores`, `ArrayLike` (Task 2)
- Produces: `BOOTSTRAP_VERSION = "group_bootstrap_v1"`, `BootstrapCI(estimate, low, high, confidence, n_groups, n_resamples, n_skipped)` ve `.as_dict()`, `group_bootstrap(labels, scores, groups, metric, *, n_resamples=2000, confidence=0.95, seed=0) -> BootstrapCI`, `macro_group_bootstrap(parts, metric, *, n_resamples, confidence, seed) -> BootstrapCI`. `parts` öğeleri `(labels, scores, groups)` üçlüleridir. `metric(y: np.ndarray, s: np.ndarray) -> float` imzasını taşır (örneğin `image_auroc`).

- [ ] **Step 1: Write the failing test** — `tests/unit/test_bootstrap.py`

```python
import numpy as np
import pytest

from adapt_vision.evaluation.bootstrap import group_bootstrap, macro_group_bootstrap
from adapt_vision.evaluation.metrics import image_auroc


def _data(seed: int = 0, n: int = 40):
    rng = np.random.default_rng(seed)
    y = np.r_[np.ones(n // 2), np.zeros(n // 2)].astype(int)
    s = y * 0.8 + rng.normal(0, 0.5, n)
    return y, s, [f"g{seed}_{i}" for i in range(n)]


def test_bootstrap_is_deterministic_and_brackets_estimate():
    y, s, g = _data()
    a = group_bootstrap(y, s, g, image_auroc, n_resamples=300, seed=1)
    b = group_bootstrap(y, s, g, image_auroc, n_resamples=300, seed=1)
    assert a == b
    assert a.low <= a.estimate <= a.high and a.estimate == image_auroc(y, s)
    assert a.n_groups == 40 and a.n_skipped == 0 and a.as_dict()["method"] == "group_bootstrap_v1"


def test_perfect_separation_gives_degenerate_interval():
    y = [1, 1, 1, 0, 0, 0]
    s = [0.9, 0.8, 0.7, 0.3, 0.2, 0.1]
    ci = group_bootstrap(y, s, list("abcdef"), image_auroc, n_resamples=200, seed=0)
    assert (ci.low, ci.estimate, ci.high) == (1.0, 1.0, 1.0)


def test_groups_not_images_are_resampled():
    """needs §13: kareler değil gruplar yeniden örneklenir (DEC-002 tekrar grupları)."""
    y = [1, 1, 1, 0, 0, 0]
    s = [0.9, 0.8, 0.7, 0.3, 0.2, 0.1]
    groups = ["pos", "pos", "pos", "neg", "neg", "neg"]
    ci = group_bootstrap(y, s, groups, image_auroc, n_resamples=1000, seed=0)
    # iki grup: yeniden örneklemlerin ~yarısı aynı grubu iki kez seçer → tek sınıf → atlanır
    assert ci.n_groups == 2 and 350 < ci.n_skipped < 650


def test_macro_bootstrap_averages_categories():
    y1, s1, g1 = _data(0)
    y2, s2, g2 = _data(1)
    ci = macro_group_bootstrap([(y1, s1, g1), (y2, s2, g2)], image_auroc, n_resamples=200,
                               seed=0)
    assert ci.estimate == pytest.approx((image_auroc(y1, s1) + image_auroc(y2, s2)) / 2)
    assert ci.n_groups == 80 and ci.low <= ci.estimate <= ci.high


def test_bootstrap_validates_inputs_and_reports_all_skipped():
    with pytest.raises(ValueError):
        group_bootstrap([1, 0], [0.1, 0.2], ["a"], image_auroc)
    with pytest.raises(ValueError):
        group_bootstrap([1, 0], [0.1, 0.2], ["a", "b"], image_auroc, confidence=1.0)
    with pytest.raises(ValueError):
        group_bootstrap([1, 0], [0.1, 0.2], ["a", "b"], image_auroc, n_resamples=0)
    with pytest.raises(ValueError):
        macro_group_bootstrap([], image_auroc)
    outcomes = set()
    for seed in range(20):
        try:
            group_bootstrap([1, 0], [0.9, 0.1], ["pos", "neg"], image_auroc, n_resamples=1,
                            seed=seed)
            outcomes.add("ok")
        except ValueError as exc:
            assert "tek sınıflı" in str(exc)
            outcomes.add("raised")
    assert outcomes == {"ok", "raised"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_bootstrap.py -q`
Expected: FAIL — `No module named 'adapt_vision.evaluation.bootstrap'`

- [ ] **Step 3: Write `src/adapt_vision/evaluation/bootstrap.py`**

```python
"""Grup düzeyi bootstrap güven aralıkları (needs §13).

Tekrar grupları (DEC-002) bağımsız örnek değildir: kareler değil gruplar yeniden örneklenir.
Tek sınıflı yeniden örneklemler atlanır ve sayısı raporlanır. Çok az grup varsa aralık zayıftır
ve bu raporda açıkça yazılır.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from adapt_vision.evaluation.metrics import ArrayLike, validate_scores

Metric = Callable[[np.ndarray, np.ndarray], float]
BOOTSTRAP_VERSION = "group_bootstrap_v1"


@dataclass(frozen=True)
class BootstrapCI:
    estimate: float
    low: float
    high: float
    confidence: float
    n_groups: int
    n_resamples: int
    n_skipped: int

    def as_dict(self) -> dict[str, float | int | str]:
        return {"method": BOOTSTRAP_VERSION, "estimate": self.estimate, "low": self.low,
                "high": self.high, "confidence": self.confidence, "n_groups": self.n_groups,
                "n_resamples": self.n_resamples, "n_skipped": self.n_skipped}


@dataclass(frozen=True)
class _Part:
    y: np.ndarray
    s: np.ndarray
    members: list[np.ndarray]


def _part(labels: ArrayLike, scores: ArrayLike, groups: Sequence[str]) -> _Part:
    y, s = validate_scores(labels, scores)
    g = np.asarray(groups)
    if g.shape != y.shape:
        raise ValueError("groups, labels ile aynı uzunlukta olmalı")
    _, inverse = np.unique(g, return_inverse=True)
    members = [np.flatnonzero(inverse == i) for i in range(int(inverse.max()) + 1)]
    return _Part(y, s, members)


def macro_group_bootstrap(
    parts: Sequence[tuple[ArrayLike, ArrayLike, Sequence[str]]],
    metric: Metric,
    *,
    n_resamples: int = 2000,
    confidence: float = 0.95,
    seed: int = 0,
) -> BootstrapCI:
    """Her parça (kategori) kendi grupları içinde yeniden örneklenir; metrik parçalarda ortalanır."""
    if not parts:
        raise ValueError("en az bir parça gerekli")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence (0, 1) aralığında olmalı")
    if n_resamples < 1:
        raise ValueError("n_resamples en az 1 olmalı")
    prepared = [_part(*p) for p in parts]
    estimate = float(np.mean([metric(p.y, p.s) for p in prepared]))
    rng = np.random.default_rng(seed)
    stats: list[float] = []
    skipped = 0
    for _ in range(n_resamples):
        values = []
        for p in prepared:
            pick = rng.integers(0, len(p.members), len(p.members))
            idx = np.concatenate([p.members[i] for i in pick])
            if p.y[idx].min() == p.y[idx].max():
                break
            values.append(metric(p.y[idx], p.s[idx]))
        else:
            stats.append(float(np.mean(values)))
            continue
        skipped += 1
    if not stats:
        raise ValueError("tüm yeniden örneklemler tek sınıflı; aralık hesaplanamaz")
    alpha = (1.0 - confidence) / 2.0
    low, high = np.quantile(stats, [alpha, 1.0 - alpha])
    return BootstrapCI(estimate, float(low), float(high), confidence,
                       sum(len(p.members) for p in prepared), n_resamples, skipped)


def group_bootstrap(
    labels: ArrayLike,
    scores: ArrayLike,
    groups: Sequence[str],
    metric: Metric,
    *,
    n_resamples: int = 2000,
    confidence: float = 0.95,
    seed: int = 0,
) -> BootstrapCI:
    return macro_group_bootstrap([(labels, scores, groups)], metric, n_resamples=n_resamples,
                                 confidence=confidence, seed=seed)
```

- [ ] **Step 4: Run tests**

Run: `uv run pytest tests/unit/test_bootstrap.py -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/evaluation/bootstrap.py tests/unit/test_bootstrap.py
git commit -m "feat(evaluation): grup düzeyi bootstrap güven aralıkları (PB-19)"
```

---

### Task 4: Kontrollü bozulma düzeneği (PB-21)

**Files:**
- Create: `src/adapt_vision/data/corruptions.py`
- Modify: `docs/protocol.md` (bozulma kataloğu v1 tablosu)
- Test: `tests/unit/test_corruptions.py`, `tests/leakage/test_heldout_corruptions.py`

**Interfaces:**
- Produces:
  - Sabitler ve enum'lar: `CORRUPTION_VERSION = "corruptions_v1"`, `REFERENCE_SIDE = 256`, `CorruptionKind` (`LIGHTING`, `BLUR`, `RESOLUTION`), `CorruptionRole` (`DEV`, `HELDOUT`).
  - Spec: `CorruptionSpec(kind, severity, role, params)`; `.name` özelliği `"blur_s2"` biçiminde ad üretir.
  - Katalog: `CATALOG: tuple[CorruptionSpec, ...]` (9 koşul), `dev_conditions()` (6 koşul), `heldout_conditions()` (3 koşul), `catalog_sha256() -> str`.
  - Fonksiyonlar: `require_dev(spec) -> None` (aksi halde `SplitViolation` fırlatır), `apply_corruption(img: np.ndarray, spec) -> np.ndarray`, `corruption_asset_id(parent_asset_id, spec) -> str`, `corruption_run(parent_asset_id, spec, *, now) -> TransformRun`.

- [ ] **Step 1: Write the failing tests** — `tests/unit/test_corruptions.py`

```python
from datetime import UTC, datetime

import numpy as np
import pytest

from adapt_vision.data.corruptions import (
    CATALOG,
    CorruptionKind,
    apply_corruption,
    catalog_sha256,
    corruption_asset_id,
    corruption_run,
    dev_conditions,
    heldout_conditions,
)
from adapt_vision.data.transforms import lineage
from adapt_vision.data.validate import laplacian_variance

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def _textured(size=(256, 256), seed=0):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, (size[1], size[0], 3), dtype=np.uint8)


def _gray(a):
    return a.astype(np.float64).mean(axis=2)


def test_catalog_has_two_dev_severities_and_one_heldout_per_kind():
    """needs §12.2: her bozulma için 2 şiddet + geliştirmede görülmeyen şiddet."""
    dev, held = dev_conditions(), heldout_conditions()
    assert len(dev) == 6 and len(held) == 3
    assert {c.kind for c in held} == set(CorruptionKind) and all(c.severity == 3 for c in held)
    assert len({c.name for c in CATALOG}) == 9 and dev[0].name == "lighting_s1"
    assert catalog_sha256() == catalog_sha256() and len(catalog_sha256()) == 64


def test_corruptions_preserve_shape_dtype_and_are_deterministic():
    img = _textured((200, 120))
    for spec in CATALOG:
        out = apply_corruption(img, spec)
        assert out.shape == img.shape and out.dtype == np.uint8
        assert np.array_equal(out, apply_corruption(img, spec))
    with pytest.raises(ValueError):
        apply_corruption(img[..., 0], CATALOG[0])


def test_lighting_ramp_darkens_left_more_and_grows_with_severity():
    img = np.full((64, 128, 3), 200, dtype=np.uint8)
    s1, s2 = (apply_corruption(img, c) for c in dev_conditions()
              if c.kind is CorruptionKind.LIGHTING)
    assert s1[:, :8].mean() < s1[:, -8:].mean()
    assert s2.mean() < s1.mean() < img.mean()


@pytest.mark.parametrize("kind", [CorruptionKind.BLUR, CorruptionKind.RESOLUTION])
def test_blur_and_resolution_remove_detail_monotonically(kind):
    img = _textured()
    levels = sorted((c for c in CATALOG if c.kind is kind), key=lambda c: c.severity)
    sharp = [laplacian_variance(_gray(apply_corruption(img, c))) for c in levels]
    assert laplacian_variance(_gray(img)) > sharp[0] > sharp[1] > sharp[2]


def test_resolution_is_noop_when_image_is_already_smaller():
    img = _textured((32, 32))
    s3 = next(c for c in heldout_conditions() if c.kind is CorruptionKind.RESOLUTION)
    assert np.array_equal(apply_corruption(img, s3), img)


def test_corruption_run_records_lineage_to_parent():
    """needs §6.2 lineage; FR-04: parametre ve kod hash'i kaydedilir."""
    spec = dev_conditions()[2]
    run = corruption_run("img_parent", spec, now=NOW)
    child = corruption_asset_id("img_parent", spec)
    assert run.output_asset_ids == (child,) and run.parameters["severity"] == spec.severity
    assert run.parameters["name"] == "corruptions_v1" and run.code_hash
    assert lineage(child, [run]) == [child, "img_parent"]
    assert corruption_run("img_parent", spec, now=NOW).id == run.id
```

`tests/leakage/test_heldout_corruptions.py`:

```python
import pytest

from adapt_vision.data.corruptions import dev_conditions, heldout_conditions, require_dev
from adapt_vision.domain.errors import ErrorCode, SplitViolation


def test_heldout_corruptions_are_blocked_in_development():
    """needs §12.2: geliştirmede görülmeyen şiddet dış dayanıklılık testi için ayrılır."""
    for spec in heldout_conditions():
        with pytest.raises(SplitViolation) as exc:
            require_dev(spec)
        assert exc.value.code is ErrorCode.SPLIT_VIOLATION
        assert exc.value.details == {"condition": spec.name}
    for spec in dev_conditions():
        require_dev(spec)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_corruptions.py tests/leakage/test_heldout_corruptions.py -q`
Expected: FAIL — `No module named 'adapt_vision.data.corruptions'`

- [ ] **Step 3: Write `src/adapt_vision/data/corruptions.py`**

```python
"""Kontrollü bozulma düzeneği (needs §12.2, §12.4, RQ5).

Bozulmalar deterministiktir (RNG yok) ve şiddetler sonuç görülmeden `CORRUPTION_VERSION` altında
sabitlenmiştir. Şiddetler model giriş ölçeğinde (`REFERENCE_SIDE` uzun kenar) tanımlıdır; böylece
1000 px ve 256 px görüntüde aynı etkiyi verir. Geometri değişmez: maskeler aynen geçerlidir.
Türev görüntü parent'ın grup kimliğini taşır; değerlendirme havuzu ve etiketler değişmez.
Şiddet 3 (`HELDOUT`) geliştirmede kullanılmaz; yalnız dış dayanıklılık testinde kullanılır.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from pydantic import Field

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.data import TransformRun
from adapt_vision.domain.errors import SplitViolation
from adapt_vision.storage.hashing import content_id, sha256_file, sha256_json

CORRUPTION_VERSION = "corruptions_v1"
REFERENCE_SIDE = 256


class CorruptionKind(StrEnum):
    LIGHTING = "lighting"
    BLUR = "blur"
    RESOLUTION = "resolution"


class CorruptionRole(StrEnum):
    DEV = "dev"
    HELDOUT = "heldout"


class CorruptionSpec(DomainModel):
    kind: CorruptionKind
    severity: int = Field(ge=1, le=3)
    role: CorruptionRole
    params: dict[str, float]

    @property
    def name(self) -> str:
        return f"{self.kind.value}_s{self.severity}"


# Aydınlatma: soldan sağa doğrusal kazanç rampası. Blur: referans ölçekte Gauss sigma'sı.
# Çözünürlük: model ölçeğindeki efektif uzun kenar (piksel).
_PARAMS: dict[CorruptionKind, dict[int, dict[str, float]]] = {
    CorruptionKind.LIGHTING: {1: {"gain_left": 0.65, "gain_right": 1.0},
                              2: {"gain_left": 0.45, "gain_right": 0.85},
                              3: {"gain_left": 0.30, "gain_right": 0.70}},
    CorruptionKind.BLUR: {1: {"sigma_ref": 1.0}, 2: {"sigma_ref": 2.0}, 3: {"sigma_ref": 3.5}},
    CorruptionKind.RESOLUTION: {1: {"long_side_ref": 128.0}, 2: {"long_side_ref": 64.0},
                                3: {"long_side_ref": 40.0}},
}

CATALOG: tuple[CorruptionSpec, ...] = tuple(
    CorruptionSpec(kind=kind, severity=sev, params=params,
                   role=CorruptionRole.DEV if sev <= 2 else CorruptionRole.HELDOUT)
    for kind, levels in _PARAMS.items() for sev, params in levels.items()
)


def dev_conditions() -> tuple[CorruptionSpec, ...]:
    return tuple(c for c in CATALOG if c.role is CorruptionRole.DEV)


def heldout_conditions() -> tuple[CorruptionSpec, ...]:
    return tuple(c for c in CATALOG if c.role is CorruptionRole.HELDOUT)


def catalog_sha256() -> str:
    return sha256_json({"version": CORRUPTION_VERSION, "reference_side": REFERENCE_SIDE,
                        "conditions": [c.model_dump(mode="json") for c in CATALOG]})


def require_dev(spec: CorruptionSpec) -> None:
    """Görülmemiş şiddet geliştirmede kullanılırsa dış test geçersizleşir (needs §12.2)."""
    if spec.role is not CorruptionRole.DEV:
        raise SplitViolation("görülmemiş (heldout) bozulma geliştirmede kullanılamaz",
                             {"condition": spec.name})


def apply_corruption(img: np.ndarray, spec: CorruptionSpec) -> np.ndarray:
    if img.ndim != 3 or img.shape[2] != 3 or img.dtype != np.uint8:
        raise ValueError("RGB uint8 (H, W, 3) görüntü bekleniyor")
    h, w = img.shape[:2]
    p = spec.params
    if spec.kind is CorruptionKind.LIGHTING:
        ramp = np.linspace(p["gain_left"], p["gain_right"], w)[None, :, None]
        return np.clip(np.rint(img.astype(np.float64) * ramp), 0, 255).astype(np.uint8)
    pil = Image.fromarray(img)
    if spec.kind is CorruptionKind.BLUR:
        sigma = p["sigma_ref"] * max(h, w) / REFERENCE_SIDE
        return np.asarray(pil.filter(ImageFilter.GaussianBlur(radius=sigma)))
    factor = p["long_side_ref"] / max(h, w)
    if factor >= 1.0:
        return img.copy()
    small = (max(1, round(w * factor)), max(1, round(h * factor)))
    return np.asarray(pil.resize(small, Image.Resampling.BOX)
                      .resize((w, h), Image.Resampling.BILINEAR))


def corruption_asset_id(parent_asset_id: str, spec: CorruptionSpec) -> str:
    return content_id("img", parent_asset_id, CORRUPTION_VERSION, spec.name)


def corruption_run(parent_asset_id: str, spec: CorruptionSpec, *, now: datetime) -> TransformRun:
    params = {"name": CORRUPTION_VERSION, "reference_side": REFERENCE_SIDE,
              **spec.model_dump(mode="json", exclude={"schema_version"})}
    return TransformRun(
        id=content_id("tr", parent_asset_id, CORRUPTION_VERSION, sha256_json(params)),
        parent_asset_ids=(parent_asset_id,),
        parameters=params,
        code_hash=sha256_file(Path(__file__)),
        output_asset_ids=(corruption_asset_id(parent_asset_id, spec),),
        created_at=now,
    )
```

- [ ] **Step 4: Run tests**

Run: `uv run pytest tests/unit/test_corruptions.py tests/leakage -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 5: Document in `docs/protocol.md`**

§5'teki "Koşullar" satırının altına ekle:

```markdown
- **Bozulma kataloğu `corruptions_v1`** (`data/corruptions.py`; sonuç görülmeden sabitlendi; şiddetler model giriş ölçeği 256 px'e göredir):

  | Tür | Şiddet 1 (dev) | Şiddet 2 (dev) | Şiddet 3 (görülmemiş, dış test) |
  |---|---|---|---|
  | Aydınlatma (soldan sağa kazanç rampası) | 0,65→1,00 | 0,45→0,85 | 0,30→0,70 |
  | Blur (Gauss σ, 256 px ölçeğinde) | 1,0 | 2,0 | 3,5 |
  | Çözünürlük kaybı (efektif uzun kenar) | 128 px | 64 px | 40 px |

  Bozulmalar yalnız değerlendirme görüntülerine uygulanır ve geometriyi değiştirmez; maskeler aynen kullanılır. Türev görüntü `TransformRun` ile parent'a bağlanır ve aynı grup kimliğini taşır. Şiddet 3, `require_dev` ile geliştirmede engellenir.
```

- [ ] **Step 6: Commit**

```bash
git add src/adapt_vision/data/corruptions.py tests/unit/test_corruptions.py tests/leakage/test_heldout_corruptions.py docs/protocol.md
git commit -m "feat(data): kontrollü bozulma düzeneği corruptions_v1 (PB-21)"
```

---

### Task 5: Kalite ölçümleri, kalite profili ve drift özeti (PB-22)

**Files:**
- Create: `src/adapt_vision/data/quality.py`, `src/adapt_vision/analysis/quality_profile.py`, `src/adapt_vision/analysis/drift.py`
- Modify: `src/adapt_vision/data/validate.py` (ölçümler `data/quality.py`'den; çıktı kolonları aynı)
- Modify: `tests/unit/test_validate.py` (`laplacian_variance` importu), `tests/unit/test_corruptions.py` (aynı)
- Test: `tests/unit/test_quality.py`, `tests/unit/test_drift.py`

**Interfaces:**
- Produces:
  - Kalite ölçümleri: `QUALITY_FEATURES = ("blur_laplacian_var", "brightness_mean", "clipped_fraction", "contrast_std")`, `laplacian_variance(gray) -> float`, `to_gray(img) -> np.ndarray`, `gray_quality(gray) -> dict[str, float]`, `image_quality(img) -> dict[str, float]`.
  - Kalite profili: `quality_table(items: Iterable[tuple[str, np.ndarray]]) -> pd.DataFrame` (kolonlar `asset_id` + `QUALITY_FEATURES`), `quality_profile(table, group_cols=()) -> pd.DataFrame` (kolonlar `*group_cols, feature, n, mean, std, p05, p50, p95`).
  - Drift: `DriftConfig(alpha=0.01, min_effect=0.5, min_samples=20)`, `DriftReport(status, n_reference, n_target, features)`; `.drifted_features` ve `.as_dict()` sağlar, `.features` tablosunun kolonları `feature, ks_stat, p_value, effect, ref_mean, target_mean, p_holm, drifted`.
  - Fonksiyonlar: `holm(pvalues) -> np.ndarray`, `drift_summary(reference, target, features, config=None) -> DriftReport`, `pca_features(reference: np.ndarray, target: np.ndarray, *, k=8, prefix="emb_pc") -> tuple[pd.DataFrame, pd.DataFrame]`.

- [ ] **Step 1: Write the failing tests**

`tests/unit/test_quality.py`:

```python
import numpy as np
import pytest

from adapt_vision.analysis.quality_profile import quality_profile, quality_table
from adapt_vision.data.quality import QUALITY_FEATURES, gray_quality, image_quality


def test_gray_quality_features():
    """needs §6.1: blur/pozlama ölçümleri (ölçüm, karar değil)."""
    flat = np.full((10, 10), 128, np.uint8)
    q = gray_quality(flat)
    assert set(q) == set(QUALITY_FEATURES)
    assert q["blur_laplacian_var"] == 0.0 and q["contrast_std"] == 0.0
    assert q["clipped_fraction"] == 0.0 and q["brightness_mean"] == pytest.approx(128 / 255)
    assert image_quality(np.stack([flat] * 3, axis=2)) == q


def test_quality_profile_summarizes_per_group_and_feature():
    """needs §6.1 'Profil': kategori/koşul bazında dağılım özeti."""
    imgs = [("a", np.full((8, 8, 3), 50, np.uint8)), ("b", np.full((8, 8, 3), 150, np.uint8))]
    table = quality_table(imgs).assign(condition="clean")
    assert list(table.columns[:5]) == ["asset_id", *QUALITY_FEATURES]
    prof = quality_profile(table, ["condition"])
    assert set(prof.feature) == set(QUALITY_FEATURES) and (prof.n == 2).all()
    b = prof.set_index("feature").loc["brightness_mean"]
    assert b["mean"] == pytest.approx(100 / 255) and b["p50"] == pytest.approx(100 / 255)
    assert list(prof.columns) == ["condition", "feature", "n", "mean", "std", "p05", "p50", "p95"]
```

`tests/unit/test_drift.py`:

```python
import numpy as np
import pandas as pd
import pytest

from adapt_vision.analysis.drift import DriftConfig, drift_summary, holm, pca_features
from adapt_vision.analysis.quality_profile import quality_table
from adapt_vision.data.corruptions import CorruptionKind, apply_corruption, dev_conditions
from adapt_vision.data.quality import QUALITY_FEATURES


def _noise(seed: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, 256, (64, 64, 3), dtype=np.uint8)


def test_holm_adjustment_known_values():
    assert holm([0.01, 0.04, 0.03]).tolist() == pytest.approx([0.03, 0.06, 0.06])


def test_same_distribution_has_no_drift():
    rng = np.random.default_rng(0)
    ref = pd.DataFrame({"x": rng.normal(0, 1, 200)})
    tgt = pd.DataFrame({"x": rng.normal(0, 1, 100)})
    rep = drift_summary(ref, tgt, ["x"])
    assert rep.status == "no_drift" and rep.drifted_features == []
    assert rep.as_dict() == {"version": "drift_v1", "status": "no_drift", "n_reference": 200,
                             "n_target": 100, "drifted_features": []}


def test_blur_corruption_is_detected_as_quality_drift():
    """needs §13 'Veri kalite aracı': enjekte edilen bulanıklık blur özelliğinde drift verir."""
    blur = next(c for c in dev_conditions() if c.kind is CorruptionKind.BLUR and c.severity == 2)
    ref = quality_table((str(i), _noise(i)) for i in range(30))
    tgt = quality_table((str(i), apply_corruption(_noise(100 + i), blur)) for i in range(30))
    rep = drift_summary(ref, tgt, QUALITY_FEATURES)
    assert rep.status == "drift" and "blur_laplacian_var" in rep.drifted_features
    assert {"p_holm", "effect", "drifted"} <= set(rep.features.columns)


def test_small_samples_are_reported_not_flagged():
    ref = pd.DataFrame({"x": np.arange(5.0)})
    tgt = pd.DataFrame({"x": np.arange(5.0) + 100})
    rep = drift_summary(ref, tgt, ["x"], DriftConfig(min_samples=20))
    assert rep.status == "insufficient_samples" and rep.drifted_features == []


def test_drift_requires_known_features():
    with pytest.raises(ValueError):
        drift_summary(pd.DataFrame({"x": [1.0]}), pd.DataFrame({"x": [1.0]}), ["y"])
    with pytest.raises(ValueError):
        drift_summary(pd.DataFrame({"x": [1.0]}), pd.DataFrame({"x": [1.0]}), [])


def test_pca_features_project_onto_reference_components():
    """needs §6.2: sabit encoder embedding'leri referansın temel bileşenlerine izdüşürülür."""
    rng = np.random.default_rng(0)
    ref = rng.normal(size=(50, 10))
    r, t = pca_features(ref, ref[:20] + 5.0, k=3)
    assert list(r.columns) == ["emb_pc1", "emb_pc2", "emb_pc3"]
    assert r.shape == (50, 3) and t.shape == (20, 3)
    assert np.allclose(r.mean().to_numpy(), 0.0, atol=1e-9)
    with pytest.raises(ValueError):
        pca_features(ref, ref[:, :5])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_quality.py tests/unit/test_drift.py -q`
Expected: FAIL — `No module named 'adapt_vision.analysis.quality_profile'`

- [ ] **Step 3: Write `src/adapt_vision/data/quality.py`**

```python
"""Görüntü kalite ölçümleri (needs §6.1 'Görsel doğrulama' ve 'Profil').

Ölçüm karar değildir: kalite alarmı tek başına silme veya karantina nedeni olmaz.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

QUALITY_FEATURES = ("blur_laplacian_var", "brightness_mean", "clipped_fraction", "contrast_std")


def laplacian_variance(gray: np.ndarray) -> float:
    g = gray.astype(np.float64)
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def to_gray(img: np.ndarray) -> np.ndarray:
    if img.ndim == 2:
        return img
    return np.asarray(Image.fromarray(img).convert("L"))


def gray_quality(gray: np.ndarray) -> dict[str, float]:
    g = np.asarray(gray)
    return {
        "blur_laplacian_var": laplacian_variance(g),
        "brightness_mean": float(g.mean() / 255.0),
        "clipped_fraction": float(((g <= 2) | (g >= 253)).mean()),
        "contrast_std": float(g.std() / 255.0),
    }


def image_quality(img: np.ndarray) -> dict[str, float]:
    return gray_quality(to_gray(img))
```

- [ ] **Step 4: Refactor `src/adapt_vision/data/validate.py`**

`laplacian_variance` fonksiyonunu dosyadan sil. `from adapt_vision.data.quality import gray_quality` ekle. `measurements.append({...})` bloğunu şununla değiştir (çıktı kolonları ve değerleri aynı kalır):

```python
        q = gray_quality(gray)
        measurements.append({"asset_id": row.asset_id,
                             **{k: q[k] for k in MEASUREMENT_COLUMNS[1:]}})
```

`tests/unit/test_validate.py` ve `tests/unit/test_corruptions.py` içinde `laplacian_variance` importunu `from adapt_vision.data.quality import laplacian_variance` olarak değiştir. `test_validate.py`'de `validate_index` importu `adapt_vision.data.validate`'ten kalır.

- [ ] **Step 5: Write `src/adapt_vision/analysis/quality_profile.py`**

```python
"""Kalite profili (needs §6.1 'Profil', §11.1 durum bileşeni `quality_profile`)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np
import pandas as pd

from adapt_vision.data.quality import QUALITY_FEATURES, image_quality

PROFILE_VERSION = "quality_profile_v1"
PROFILE_COLUMNS = ["feature", "n", "mean", "std", "p05", "p50", "p95"]


def quality_table(items: Iterable[tuple[str, np.ndarray]]) -> pd.DataFrame:
    rows = [{"asset_id": asset_id, **image_quality(img)} for asset_id, img in items]
    return pd.DataFrame(rows, columns=["asset_id", *QUALITY_FEATURES])


def _q05(values: pd.Series) -> float:
    return float(values.quantile(0.05))


def _q95(values: pd.Series) -> float:
    return float(values.quantile(0.95))


def quality_profile(table: pd.DataFrame, group_cols: Sequence[str] = ()) -> pd.DataFrame:
    id_vars = [c for c in table.columns if c not in QUALITY_FEATURES]
    long = table.melt(id_vars=id_vars, value_vars=list(QUALITY_FEATURES), var_name="feature")
    out = long.groupby([*group_cols, "feature"], sort=True)["value"].agg(
        n="size", mean="mean", std="std", p05=_q05, p50="median", p95=_q95
    ).reset_index()
    return out[[*group_cols, *PROFILE_COLUMNS]]
```

- [ ] **Step 6: Write `src/adapt_vision/analysis/drift.py`**

```python
"""Etiketsiz drift özeti (needs §6.1 'İzleme', §6.2 'Drift').

Referans pencere train'dir. Özellik başına iki örneklemli KS testi ve standartlaştırılmış ortalama
farkı hesaplanır; p-değerleri Holm ile düzeltilir (çoklu test). Asgari örnek sayısı altında drift
bayrağı verilmez. Drift bir olaydır: yeniden eğitim veya fiziksel arıza kararı değildir ve etiketli
performans düşüşünden ayrı raporlanır.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import pandas as pd
from pydantic import Field
from scipy import stats

from adapt_vision.domain.base import DomainModel

DRIFT_VERSION = "drift_v1"
DriftStatus = Literal["drift", "no_drift", "insufficient_samples"]


class DriftConfig(DomainModel):
    alpha: float = Field(default=0.01, gt=0, lt=1)
    min_effect: float = Field(default=0.5, ge=0)
    min_samples: int = Field(default=20, ge=2)


@dataclass(frozen=True)
class DriftReport:
    status: DriftStatus
    n_reference: int
    n_target: int
    features: pd.DataFrame

    @property
    def drifted_features(self) -> list[str]:
        return [str(f) for f in self.features.loc[self.features.drifted, "feature"]]

    def as_dict(self) -> dict[str, Any]:
        return {"version": DRIFT_VERSION, "status": self.status, "n_reference": self.n_reference,
                "n_target": self.n_target, "drifted_features": self.drifted_features}


def holm(pvalues: Sequence[float]) -> np.ndarray:
    p = np.asarray(pvalues, dtype=np.float64)
    order = np.argsort(p)
    m = p.size
    adjusted = np.maximum.accumulate((m - np.arange(m)) * p[order])
    out = np.empty(m)
    out[order] = np.minimum(adjusted, 1.0)
    return out


def drift_summary(
    reference: pd.DataFrame,
    target: pd.DataFrame,
    features: Sequence[str],
    config: DriftConfig | None = None,
) -> DriftReport:
    config = config or DriftConfig()
    missing = [f for f in features if f not in reference.columns or f not in target.columns]
    if not features or missing:
        raise ValueError(f"drift için bilinen özellikler gerekli; eksik: {missing}")
    rows = []
    for feature in features:
        r = reference[feature].to_numpy(dtype=np.float64)
        t = target[feature].to_numpy(dtype=np.float64)
        ks = stats.ks_2samp(r, t)
        std = r.std(ddof=1) if r.size > 1 else 0.0
        rows.append({"feature": feature, "ks_stat": float(ks.statistic),
                     "p_value": float(ks.pvalue),
                     "effect": float(abs(t.mean() - r.mean()) / (std + 1e-12)),
                     "ref_mean": float(r.mean()), "target_mean": float(t.mean())})
    table = pd.DataFrame(rows)
    table["p_holm"] = holm(table.p_value)
    enough = len(reference) >= config.min_samples and len(target) >= config.min_samples
    table["drifted"] = enough & (table.p_holm < config.alpha) & (table.effect >= config.min_effect)
    if not enough:
        status: DriftStatus = "insufficient_samples"
    else:
        status = "drift" if bool(table.drifted.any()) else "no_drift"
    return DriftReport(status, len(reference), len(target), table)


def pca_features(
    reference: np.ndarray, target: np.ndarray, *, k: int = 8, prefix: str = "emb_pc"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sabit encoder embedding'lerini referansın ilk k temel bileşenine izdüşürür."""
    if reference.ndim != 2 or target.ndim != 2 or reference.shape[1] != target.shape[1]:
        raise ValueError("referans ve hedef aynı boyutlu (N, D) matrisler olmalı")
    mean = reference.mean(axis=0)
    _, _, vt = np.linalg.svd(reference - mean, full_matrices=False)
    k = min(k, vt.shape[0])
    columns = [f"{prefix}{i + 1}" for i in range(k)]

    def project(x: np.ndarray) -> pd.DataFrame:
        return pd.DataFrame((x - mean) @ vt[:k].T, columns=columns)

    return project(reference), project(target)
```

- [ ] **Step 7: Run tests**

Run: `uv run pytest -q && uv run ruff check .`
Expected: PASS (validate testleri dahil tüm takım yeşil)

- [ ] **Step 8: Commit**

```bash
git add src/adapt_vision/data/quality.py src/adapt_vision/data/validate.py src/adapt_vision/analysis tests/unit/test_quality.py tests/unit/test_drift.py tests/unit/test_validate.py tests/unit/test_corruptions.py
git commit -m "feat(analysis): kalite profili ve Holm düzeltmeli drift özeti (PB-22)"
```

---
### Task 6: Ortak görsel yardımcılar ve sabit encoder embedding'i (PB-22, drift girdisi)

**Files:**
- Create: `src/adapt_vision/vision/common.py`, `src/adapt_vision/vision/embedding.py`
- Modify: `src/adapt_vision/vision/patchcore.py` (ortak yardımcıları kullanır; davranış aynı)
- Test: `tests/unit/test_vision_common.py`, `tests/unit/test_embedding.py`

**Interfaces:**
- Produces: `IMAGENET_MEAN`, `IMAGENET_STD`, `seed_everything(seed) -> None`, `resolve_device(name) -> torch.device`, `padded_batches(images, *, image_size, batch_size, device, normalize: bool) -> Iterator[tuple[torch.Tensor, list[PadInfo]]]`, `EMBEDDER_ID`, `ImageEmbedder(*, pre_trained=True, image_size=224, batch_size=16, device="auto")` ve `.embed(images) -> np.ndarray (N, 512)` ile `.id: str`.

- [ ] **Step 1: Write the failing tests**

`tests/unit/test_vision_common.py`:

```python
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from adapt_vision.vision.common import (  # noqa: E402
    IMAGENET_MEAN,
    padded_batches,
    resolve_device,
    seed_everything,
)


def test_padded_batches_resize_pad_and_optionally_normalize():
    imgs = [np.full((20, 40, 3), 255, np.uint8)] * 3
    raw = list(padded_batches(imgs, image_size=32, batch_size=2, device=torch.device("cpu"),
                              normalize=False))
    assert [x.shape[0] for x, _ in raw] == [2, 1] and raw[0][0].shape[1:] == (3, 32, 32)
    assert raw[0][1][0].pad_top == 8 and float(raw[0][0][0, 0, 16, 16]) == 1.0
    assert float(raw[0][0][0, 0, 0, 0]) == 0.0  # pad bölgesi
    norm = next(padded_batches(imgs, image_size=32, batch_size=2, device=torch.device("cpu"),
                               normalize=True))[0]
    assert float(norm[0, 0, 16, 16]) == pytest.approx((1.0 - IMAGENET_MEAN[0]) / 0.229)


def test_seed_everything_fixes_numpy_global_and_torch():
    seed_everything(3)
    a = (np.random.rand(), float(torch.rand(1)))  # noqa: NPY002
    seed_everything(3)
    assert a == (np.random.rand(), float(torch.rand(1)))  # noqa: NPY002
    assert resolve_device("cpu").type == "cpu"
```

`tests/unit/test_embedding.py`:

```python
import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torchvision")

from adapt_vision.vision.embedding import ImageEmbedder  # noqa: E402
from tests.fixtures.synthetic import smooth_rgb  # noqa: E402


def test_embedder_returns_fixed_size_deterministic_vectors():
    """needs §6.2: drift için sabit (eğitilmeyen) encoder embedding'i."""
    torch.manual_seed(0)
    emb = ImageEmbedder(pre_trained=False, image_size=32, batch_size=2, device="cpu")
    imgs = [smooth_rgb(0, (40, 30)), smooth_rgb(1, (20, 20)), smooth_rgb(2, (32, 32))]
    a = emb.embed(imgs)
    assert a.shape == (3, 512) and np.isfinite(a).all() and emb.id == "resnet18_random"
    assert np.array_equal(a, emb.embed(imgs))
    with pytest.raises(ValueError):
        emb.embed([])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_vision_common.py tests/unit/test_embedding.py -q`
Expected: FAIL — `No module named 'adapt_vision.vision.common'`

- [ ] **Step 3: Write `src/adapt_vision/vision/common.py`**

```python
"""Görsel adapter'ların ortak yardımcıları: tohumlama, cihaz seçimi, tensör hazırlığı.

Ön işleme kendi `resize_pad` dönüşümümüzdür (en-boy oranı korunur, kırpma yok; needs §7.2).
"""

from __future__ import annotations

import random
from collections.abc import Iterator, Sequence

import numpy as np
import torch
from PIL import Image

from adapt_vision.data.transforms import PadInfo, ResizePadSpec, resize_pad

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def seed_everything(seed: int) -> None:
    """Anomalib KCenterGreedy, SparseRandomProjection(random_state=None) ile NumPy'nin global
    RNG'sini kullanır; yalnız torch seed'i coreset seçimini tekrarlanabilir yapmaz (NFR-01)."""
    random.seed(seed)
    np.random.seed(seed)  # noqa: NPY002 — üçüncü taraf kod global RNG'ye bağlı
    torch.manual_seed(seed)


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


def padded_batches(
    images: Sequence[np.ndarray],
    *,
    image_size: int,
    batch_size: int,
    device: torch.device,
    normalize: bool,
) -> Iterator[tuple[torch.Tensor, list[PadInfo]]]:
    spec = ResizePadSpec(target=image_size)
    mean = torch.tensor(IMAGENET_MEAN, device=device).view(1, 3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=device).view(1, 3, 1, 1)
    for start in range(0, len(images), batch_size):
        tensors, infos = [], []
        for arr in images[start: start + batch_size]:
            padded, info = resize_pad(Image.fromarray(arr).convert("RGB"), spec, is_mask=False)
            tensors.append(torch.from_numpy(np.asarray(padded, dtype=np.float32) / 255.0))
            infos.append(info)
        x = torch.stack(tensors).permute(0, 3, 1, 2).to(device)
        yield ((x - mean) / std if normalize else x), infos
```

- [ ] **Step 4: Refactor `src/adapt_vision/vision/patchcore.py`**

Aşağıdakileri dosyadan sil: `IMAGENET_MEAN/STD` sabitleri, `_seed_everything`, `_resolve_device`, `__init__` içindeki `self._mean`/`self._std` satırları ve `random` importu. Kullanılmayan `Iterator` ile `ResizePadSpec`/`resize_pad`/`Image` importlarını da kaldır. Yerlerine şunları ekle:

```python
from adapt_vision.vision.common import padded_batches, resolve_device, seed_everything
```

`self.device = resolve_device(config.device)` ve `fit` içinde `seed_everything(self.seed)` kullan. `_batches` gövdesi şu olsun:

```python
    def _batches(self, images: Sequence[np.ndarray]):
        return padded_batches(images, image_size=self.config.image_size,
                              batch_size=self.config.batch_size, device=self.device,
                              normalize=True)
```

Başka bir modülün bu sabitleri `patchcore`'dan alıp almadığını kontrol et: `uv run python -c "import adapt_vision"` ve `grep -rn "patchcore import" src tests`. Yalnız `PatchCoreAdapter` ile `PatchCoreConfig` import ediliyor olmalı.

- [ ] **Step 5: Write `src/adapt_vision/vision/embedding.py`**

```python
"""Sabit encoder embedding'i (needs §6.2 drift). Eğitilmez; yalnız dağılım izlemesi içindir.

Ağırlık kimliği (`id`) her drift kaydına yazılır. Ön eğitimli ağırlıklar torchvision'dan gelir.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import torch
from torchvision.models import ResNet18_Weights, resnet18

from adapt_vision.vision.common import padded_batches, resolve_device

EMBEDDER_ID = "torchvision_resnet18_imagenet1k_v1"


class ImageEmbedder:
    def __init__(
        self,
        *,
        pre_trained: bool = True,
        image_size: int = 224,
        batch_size: int = 16,
        device: str = "auto",
    ) -> None:
        self.image_size, self.batch_size = image_size, batch_size
        self.device = resolve_device(device)
        net = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1 if pre_trained else None)
        net.fc = torch.nn.Identity()
        self.net = net.eval().to(self.device)
        self.id = EMBEDDER_ID if pre_trained else "resnet18_random"

    def embed(self, images: Sequence[np.ndarray]) -> np.ndarray:
        if len(images) == 0:
            raise ValueError("embedding için en az bir görüntü gerekli")
        out = []
        with torch.no_grad():
            for x, _ in padded_batches(images, image_size=self.image_size,
                                       batch_size=self.batch_size, device=self.device,
                                       normalize=True):
                out.append(self.net(x).float().cpu().numpy())
        return np.concatenate(out)
```

- [ ] **Step 6: Run tests**

Run: `uv run pytest -q && uv run ruff check .`
Expected: PASS. `test_patchcore_adapter.py` ve `test_baseline.py` değişmeden yeşil kalmalı; refactor davranışı değiştirmez.

- [ ] **Step 7: Commit**

```bash
git add src/adapt_vision/vision tests/unit/test_vision_common.py tests/unit/test_embedding.py
git commit -m "refactor(vision): ortak tensör/tohum yardımcıları; sabit encoder embedding'i (PB-22)"
```

---

### Task 7: EfficientAD adapter'ı (PB-18)

**Files:**
- Create: `src/adapt_vision/vision/efficientad.py`, `docs/decisions/ADR-010-efficientad-training.md`
- Modify: `src/adapt_vision/vision/base.py` (`FitReport` genelleşir, protokole `localizes` eklenir), `src/adapt_vision/vision/patchcore.py` (`FitReport` anahtar sözcüklerle çağrılır, `localizes = True` eklenir), `docs/data_card.md` (harici ön eğitim varlıkları)
- Test: `tests/unit/test_efficientad_adapter.py`

**Sprint 3 API spike bulguları (anomalib 2.7.0, plan öncesi doğrulandı):**
- **Giriş:** `EfficientAdModel` girişi [0,1] aralığında alır ve ImageNet normalizasyonunu içeride yapar. Autoencoder en az 256 px giriş ister; 64 px girişte `enconv6` hata verir.
- **Eğitim modu:** `model(batch=x, batch_imagenet=p)` çağrısı `(loss_st, loss_ae, loss_stae)` döndürür. Ceza görüntüsü (`batch_imagenet`) zorunludur.
- **Değerlendirme modu:** `model(x)`, `InferenceBatch(pred_score (N,1), anomaly_map (N,1,H,W))` döndürür.
- **Teacher:** Teacher parametreleri varsayılan olarak `requires_grad=True`. Dondurmak adapter'ın sorumluluğudur.
- **Durum sözlüğü:** `mean_std` ve `quantiles`, `ParameterDict` olarak `state_dict` içindedir.
- **Quantile sızıntısı:** Lightning modülü (`on_validation_start`) quantile'ları doğrulama yükleyicisinde hesaplar. Bizde bu değerlendirme verisi olurdu. Bu yüzden eğitim döngüsü adapter'da yazılır.

**Interfaces:**
- Consumes: `padded_batches`, `resolve_device`, `seed_everything` (Task 6), `map_to_original`
- Produces:
  - `FitReport(n_images, seconds, memory_bank_size=None, train_steps=None, final_loss=None)`.
  - `AnomalyModel.localizes: bool`.
  - `EfficientAdConfig(model_size="small", image_size=256, train_steps=10_000, lr=1e-4, weight_decay=1e-5, quantile_holdout=0.1, batch_size=8, device="auto")`.
  - `EfficientAdAdapter(config, *, seed, teacher_weights: Path | None = None, penalty_paths: Sequence[Path] = ())`: `.fit`, `.predict`, `.save(path) -> sha256` ve `EfficientAdAdapter.load(path, *, seed)` sağlar. `.teacher_weights_sha256` alanı ağırlık hash'ini tutar.
  - `penalty_tensor(path, image_size, rng) -> torch.Tensor (1,3,S,S)`.

- [ ] **Step 1: Generalize `FitReport` and the protocol** — `src/adapt_vision/vision/base.py`

```python
@dataclass(frozen=True)
class FitReport:
    n_images: int
    seconds: float
    memory_bank_size: int | None = None  # PatchCore
    train_steps: int | None = None  # EfficientAD
    final_loss: float | None = None


class AnomalyModel(Protocol):
    family: str
    localizes: bool  # piksel haritası anlamlı mı (klasik referans: hayır)

    def fit(self, images: Sequence[np.ndarray]) -> FitReport: ...

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]: ...

    def save(self, path: Path) -> str: ...
```

`vision/patchcore.py` içinde `family = "patchcore"` satırının altına `localizes = True` ekle. `fit` dönüşünü şöyle değiştir:

```python
        return FitReport(n_images=len(images), seconds=time.perf_counter() - start,
                         memory_bank_size=int(self._model.memory_bank.shape[0]))
```

Run: `uv run pytest tests/unit/test_patchcore_adapter.py tests/integration/test_baseline.py -q`
Expected: PASS

- [ ] **Step 2: Write the failing test** — `tests/unit/test_efficientad_adapter.py`

```python
import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("anomalib")

from pydantic import ValidationError  # noqa: E402

from adapt_vision.vision.efficientad import EfficientAdAdapter, EfficientAdConfig  # noqa: E402
from tests.fixtures.synthetic import write_rgb  # noqa: E402

CFG = EfficientAdConfig(train_steps=2, batch_size=4, device="cpu")


def _normal(seed):
    rng = np.random.default_rng(seed)
    base = np.full((48, 80, 3), 120, dtype=np.int16)
    return np.clip(base + rng.integers(-6, 7, base.shape), 0, 255).astype(np.uint8)


@pytest.fixture(scope="module")
def penalty(tmp_path_factory):
    root = tmp_path_factory.mktemp("penalty")
    return [write_rgb(root / f"p{i}.png", (64, 48), 900 + i) for i in range(3)]


@pytest.fixture(scope="module")
def fitted(penalty):
    model = EfficientAdAdapter(CFG, seed=0, penalty_paths=penalty)
    before = {k: v.clone() for k, v in model._model.teacher.state_dict().items()}
    report = model.fit([_normal(i) for i in range(5)])
    return model, report, before


def test_fit_trains_student_with_frozen_teacher_and_train_quantiles(fitted):
    """ADR-010: teacher donuk; harita quantile'ları train içi ayrılmış görüntülerden."""
    model, report, before = fitted
    assert report.n_images == 5 and report.train_steps == 2 and np.isfinite(report.final_loss)
    after = model._model.teacher.state_dict()
    assert all(torch.equal(before[k], after[k]) for k in before)
    assert model._model.is_set(model._model.mean_std) and model._model.is_set(model._model.quantiles)
    assert model.localizes and model.family == "efficientad"


def test_predict_returns_scores_and_original_coordinate_maps(fitted):
    """FR-05/FR-06: skor + orijinal koordinatlı ısı haritası."""
    model, _, _ = fitted
    a, b = model.predict([_normal(100), _normal(101)[:40, :60]])
    assert a.anomaly_map.shape == (48, 80) and b.anomaly_map.shape == (40, 60)
    assert np.isfinite([a.score, b.score]).all() and a.anomaly_map.dtype == np.float32


def test_fit_is_deterministic_on_cpu_for_same_seed(penalty):
    """NFR-01: aynı seed + aynı veri → aynı skorlar (CPU)."""
    scores = []
    for _ in range(2):
        model = EfficientAdAdapter(CFG, seed=7, penalty_paths=penalty)
        model.fit([_normal(i) for i in range(4)])
        scores.append([o.score for o in model.predict([_normal(50)])])
    assert scores[0] == pytest.approx(scores[1], abs=1e-6)


def test_save_load_roundtrip_reproduces_scores(fitted, tmp_path):
    model, _, _ = fitted
    sha = model.save(tmp_path / "ead.pt")
    loaded = EfficientAdAdapter.load(tmp_path / "ead.pt", seed=0)
    img = [_normal(200)]
    assert len(sha) == 64
    assert loaded.predict(img)[0].score == pytest.approx(model.predict(img)[0].score, abs=1e-6)


def test_teacher_weights_are_loaded_and_hashed(tmp_path, penalty):
    donor = EfficientAdAdapter(CFG, seed=1)
    path = tmp_path / "pretrained_teacher_small.pth"
    torch.save(donor._model.teacher.state_dict(), path)
    model = EfficientAdAdapter(CFG, seed=2, teacher_weights=path, penalty_paths=penalty)
    w = "conv1.weight"
    assert torch.equal(model._model.teacher.state_dict()[w], donor._model.teacher.state_dict()[w])
    assert model.teacher_weights_sha256 is not None and len(model.teacher_weights_sha256) == 64
    assert not any(p.requires_grad for p in model._model.teacher.parameters())


def test_fit_requires_penalty_and_two_images(penalty):
    with pytest.raises(ValueError, match="ceza"):
        EfficientAdAdapter(CFG, seed=0).fit([_normal(0), _normal(1)])
    with pytest.raises(ValueError, match="iki"):
        EfficientAdAdapter(CFG, seed=0, penalty_paths=penalty).fit([_normal(0)])
    with pytest.raises(RuntimeError):
        EfficientAdAdapter(CFG, seed=0).predict([_normal(0)])
    with pytest.raises(ValidationError):
        EfficientAdConfig(image_size=128)
```

- [ ] **Step 3: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_efficientad_adapter.py -q`
Expected: FAIL — `No module named 'adapt_vision.vision.efficientad'`

- [ ] **Step 4: Write `src/adapt_vision/vision/efficientad.py`**

```python
"""Anomalib EfficientAD adapter'ı (ADR-001, ADR-010, needs §7.1 [S5]).

Eğitim döngüsü Anomalib'in Lightning modülü olmadan, `EfficientAdModel` üzerinde yazılır.
Lightning sürümü harita quantile'larını doğrulama verisinde hesaplar; bu projede o veri
değerlendirme kümesidir. Bu adapter quantile'ları train'den ayrılan normal görüntülerde
(`quantile_holdout`) hesaplar, böylece değerlendirme verisi fit'e girmez (needs §5.3).
ImageNet ceza terimi orijinal yöntemin parçasıdır; ceza görüntüleri (Imagenette) dışarıdan
verilir. Teacher ağırlıkları önceden eğitilmiştir ve dondurulur.
"""

from __future__ import annotations

import time
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Literal

import numpy as np
import torch
from anomalib.models.image.efficient_ad.torch_model import EfficientAdModel, EfficientAdModelSize
from PIL import Image
from pydantic import Field

from adapt_vision.data.transforms import PadInfo, map_to_original
from adapt_vision.domain.base import DomainModel
from adapt_vision.storage.hashing import sha256_file
from adapt_vision.vision.base import FitReport, ModelOutput
from adapt_vision.vision.common import padded_batches, resolve_device, seed_everything

TEACHER_OUT_CHANNELS = 384
MIN_IMAGE_SIZE = 256  # autoencoder'ın kabul ettiği en küçük giriş (Sprint 3 API spike'ı)
GRAYSCALE_P = 0.3  # Anomalib ceza dönüşümündeki RandomGrayscale olasılığı


class EfficientAdConfig(DomainModel):
    model_size: Literal["small", "medium"] = "small"
    image_size: int = Field(default=256, ge=MIN_IMAGE_SIZE)
    train_steps: int = Field(default=10_000, ge=1)  # makale 70 000; DEC-003 pilotla sabitler
    lr: float = Field(default=1e-4, gt=0)
    weight_decay: float = Field(default=1e-5, ge=0)
    quantile_holdout: float = Field(default=0.1, gt=0, lt=1)
    batch_size: int = Field(default=8, ge=1)  # tahmin/istatistik batch'i; eğitim batch'i 1
    device: str = "auto"


def penalty_tensor(path: Path, image_size: int, rng: np.random.Generator) -> torch.Tensor:
    """Anomalib ceza dönüşümü: 2× boyuta resize, p=0,3 gri ton, merkez kırpma, [0, 1]."""
    with Image.open(path) as img:
        big = img.convert("RGB").resize((2 * image_size, 2 * image_size),
                                        Image.Resampling.BILINEAR)
    if rng.random() < GRAYSCALE_P:
        big = big.convert("L").convert("RGB")
    off = image_size // 2
    crop = big.crop((off, off, off + image_size, off + image_size))
    arr = np.asarray(crop, dtype=np.float32) / 255.0
    return torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0)


class EfficientAdAdapter:
    family = "efficientad"
    localizes = True

    def __init__(
        self,
        config: EfficientAdConfig,
        *,
        seed: int,
        teacher_weights: Path | None = None,
        penalty_paths: Sequence[Path] = (),
    ) -> None:
        self.config, self.seed = config, seed
        self.device = resolve_device(config.device)
        self.penalty_paths = tuple(penalty_paths)
        self.teacher_weights_sha256: str | None = None
        torch.manual_seed(seed)
        size = EfficientAdModelSize.S if config.model_size == "small" else EfficientAdModelSize.M
        self._model = EfficientAdModel(teacher_out_channels=TEACHER_OUT_CHANNELS, model_size=size)
        if teacher_weights is not None:
            state = torch.load(teacher_weights, map_location="cpu", weights_only=True)
            self._model.teacher.load_state_dict(state)
            self.teacher_weights_sha256 = sha256_file(teacher_weights)
        self._model.teacher.eval().requires_grad_(False)
        self._model.to(self.device)
        self._fitted = False

    def _batches(self, images: Sequence[np.ndarray]) -> Iterator[tuple[torch.Tensor, list[PadInfo]]]:
        return padded_batches(images, image_size=self.config.image_size,
                              batch_size=self.config.batch_size, device=self.device,
                              normalize=False)

    def _teacher_mean_std(self, train: torch.Tensor) -> dict[str, torch.Tensor]:
        total = total_sq = None
        count = 0
        with torch.no_grad():
            for start in range(0, len(train), self.config.batch_size):
                out = self._model.teacher(train[start: start + self.config.batch_size])
                s, sq = out.sum(dim=(0, 2, 3)), (out ** 2).sum(dim=(0, 2, 3))
                total = s if total is None else total + s
                total_sq = sq if total_sq is None else total_sq + sq
                count += out.shape[0] * out.shape[2] * out.shape[3]
        mean = total / count
        std = torch.sqrt(torch.clamp(total_sq / count - mean ** 2, min=1e-12))
        return {"mean": mean.view(1, -1, 1, 1), "std": std.view(1, -1, 1, 1)}

    def _map_quantiles(self, hold: Sequence[np.ndarray]) -> dict[str, torch.Tensor]:
        st, ae = [], []
        with torch.no_grad():
            for x, _ in self._batches(hold):
                map_st, map_ae = self._model.get_maps(x, normalize=False)
                st.append(map_st.flatten().cpu().numpy())
                ae.append(map_ae.flatten().cpu().numpy())
        st_all, ae_all = np.concatenate(st), np.concatenate(ae)
        values = {"qa_st": np.quantile(st_all, 0.9), "qb_st": np.quantile(st_all, 0.995),
                  "qa_ae": np.quantile(ae_all, 0.9), "qb_ae": np.quantile(ae_all, 0.995)}
        return {k: torch.tensor(float(v), device=self.device) for k, v in values.items()}

    @staticmethod
    def _freeze(params: torch.nn.ParameterDict) -> None:
        for p in params.values():
            p.requires_grad_(False)

    def fit(self, images: Sequence[np.ndarray]) -> FitReport:
        if len(images) < 2:
            raise ValueError("EfficientAD için en az iki normal görüntü gerekli (fit + quantile)")
        if not self.penalty_paths:
            raise ValueError("ImageNet ceza görüntüleri gerekli (penalty_paths)")
        start = time.perf_counter()
        seed_everything(self.seed)
        rng = np.random.default_rng(self.seed)
        order = rng.permutation(len(images))
        n_hold = max(1, round(len(images) * self.config.quantile_holdout))
        hold = [images[i] for i in order[:n_hold]]
        train = torch.cat([x for x, _ in self._batches([images[i] for i in order[n_hold:]])])
        model = self._model
        model.mean_std.update(self._teacher_mean_std(train))
        self._freeze(model.mean_std)

        steps = self.config.train_steps
        params = list(model.student.parameters()) + list(model.ae.parameters())
        optimizer = torch.optim.Adam(params, lr=self.config.lr,
                                     weight_decay=self.config.weight_decay)
        scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=max(1, int(0.95 * steps)),
                                                    gamma=0.1)
        model.train()
        model.teacher.eval()
        loss = torch.zeros(())
        for _ in range(steps):
            i = int(rng.integers(len(train)))
            path = self.penalty_paths[int(rng.integers(len(self.penalty_paths)))]
            penalty = penalty_tensor(path, self.config.image_size, rng).to(self.device)
            loss_st, loss_ae, loss_stae = model(batch=train[i: i + 1], batch_imagenet=penalty)
            loss = loss_st + loss_ae + loss_stae
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            scheduler.step()
        model.eval()
        model.quantiles.update(self._map_quantiles(hold))
        self._freeze(model.quantiles)
        self._fitted = True
        if self.device.type == "cuda":
            torch.cuda.synchronize()
        return FitReport(n_images=len(images), seconds=time.perf_counter() - start,
                         train_steps=steps, final_loss=float(loss.detach().cpu()))

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]:
        if not self._fitted:
            raise RuntimeError("predict öncesi fit (veya load) gerekli")
        self._model.eval()
        outputs: list[ModelOutput] = []
        with torch.no_grad():
            for x, infos in self._batches(images):
                batch = self._model(x)
                scores = batch.pred_score.detach().float().cpu().numpy().reshape(-1)
                maps = batch.anomaly_map.detach().float().cpu().numpy()[:, 0]
                outputs += [ModelOutput(float(s), map_to_original(m, info, nearest=False)
                                        .astype(np.float32))
                            for s, m, info in zip(scores, maps, infos, strict=True)]
        return outputs

    def save(self, path: Path) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"config": self.config.model_dump(mode="json"),
                    "state_dict": self._model.state_dict(),
                    "teacher_weights_sha256": self.teacher_weights_sha256}, path)
        return sha256_file(path)

    @classmethod
    def load(cls, path: Path, *, seed: int) -> EfficientAdAdapter:
        """Teacher dahil tüm ağırlıklar state_dict'ten gelir (ağ indirmesi yok)."""
        payload = torch.load(path, map_location="cpu", weights_only=True)
        adapter = cls(EfficientAdConfig.model_validate(payload["config"]), seed=seed)
        adapter._model.load_state_dict(payload["state_dict"])
        adapter._model.to(adapter.device).eval()
        adapter.teacher_weights_sha256 = payload["teacher_weights_sha256"]
        adapter._fitted = True
        return adapter
```

- [ ] **Step 5: Run tests**

Run: `uv run pytest tests/unit/test_efficientad_adapter.py -q && uv run pytest -q && uv run ruff check .`
Expected: PASS. CPU'da bu modül yaklaşık 30–60 saniye sürer: her fit 2 adım ve 256 px giriş içerir.

- [ ] **Step 6: Write `docs/decisions/ADR-010-efficientad-training.md`**

```markdown
# ADR-010 — EfficientAD eğitim döngüsü, quantile kaynağı ve harici varlıklar

**Tarih:** 2026-11-10 · **Durum:** Kabul · **İlgili:** ADR-001, needs §5.3, §7.1, PB-18

## Bağlam
- **Lightning modülü:** Anomalib 2.7.0'ın `EfficientAd` Lightning modülü, harita normalizasyon quantile'larını (`qa/qb_st`, `qa/qb_ae`) `on_validation_start` içinde doğrulama yükleyicisinden hesaplar. Bu projede tek değerlendirme verisi `dev_search`'tür. Quantile'ları orada hesaplamak skorları değerlendirme verisine göre ölçekler; bu bir sızıntıdır.
- **Spike bulguları:** Sprint 3 API spike'ı şunları gösterdi:
  - Autoencoder en az 256 px giriş ister.
  - Teacher parametreleri varsayılan olarak eğitilebilirdir.
  - Eğitim adımı ImageNet ceza görüntüsü (`batch_imagenet`) zorunlu tutar.

## Karar
1. **Eğitim döngüsü:** Döngü `vision/efficientad.py` içinde, `EfficientAdModel` üzerinde yazılır. Ayarlar:
   - Adam optimizer (lr 1e-4, weight decay 1e-5);
   - StepLR, adımların %95'inde ×0,1;
   - makaledeki gibi eğitim batch'i 1;
   - kayıp `loss_st + loss_ae + loss_stae`.
2. **Quantile kaynağı:** Harita quantile'ları train'den seed'li olarak ayrılan %10 normal görüntüde (`quantile_holdout`) hesaplanır. Teacher kanal ortalaması ve std'si kalan fit görüntülerinde hesaplanır. Değerlendirme verisi fit'e hiç girmez.
3. **Teacher:** Teacher, Anomalib sürüm varlığı `efficientad_pretrained_weights.zip` içindeki `pretrained_teacher_{small,medium}.pth` dosyasından yüklenir ve dondurulur. Dosyanın SHA-256'sı her koşunun `metrics.json` dosyasına yazılır.
4. **Ceza görüntüleri:** Ceza terimi için Imagenette (`imagenette2`, train bölmesi) kullanılır. Dönüşüm Anomalib ile aynıdır: 2× resize, p=0,3 gri ton, merkez kırpma. Ceza görüntüleri yalnız eğitim kaybına girer; değerlendirilmez ve yeniden dağıtılmaz.
5. **Eğitim adımı:** Makalede 70 000 adım var. Deney döngüsünde her politika en fazla 8 fit yapabileceği için 70 000 adım bütçeye sığmaz. Başlangıç değeri 10 000 adımdır. Pilot, capsule'da 2 500 / 5 000 / 10 000 / 20 000 adımlık bir kalite–maliyet eğrisi ölçer; nihai değer DEC-003'te dondurulur.
6. **Tekrarlanabilirlik:** CPU'da aynı seed aynı skoru verir ve bu testle korunur. GPU'da cuDNN işlemleri bit düzeyinde deterministik değildir; tekrarlanabilirlik seed varyansı olarak raporlanır (NFR-01).

## Sonuçlar
- Bizim EfficientAD sonuçlarımız, Anomalib'in hazır Lightning koşusundan farklı bir quantile kaynağı kullanır; bu fark tezde açıkça yazılır.
- Colab'da iki ağ indirmesi gerekir: teacher ağırlıkları (~birkaç MB) ve Imagenette (~1,5 GB). Notebook ikisinin de SHA-256'sını yazdırır.

## Reddedilen alternatifler
- Lightning `Engine` + `val_dataloader = train'in bir kesiti`: Yapılandırma Anomalib datamodule'üne bağlanır ve kendi split/lineage sözleşmemizi aşar.
- Ceza teriminin kapatılması: Yöntemden sapma olur ve ikinci ailenin literatürle karşılaştırılabilirliğini bozar.
```

- [ ] **Step 7: Update `docs/data_card.md`**

Dosyanın sonuna ekle:

```markdown
## Harici ön eğitim varlıkları (Sprint 3)

| Varlık | Kaynak | Kullanım | Lisans / koşul |
|---|---|---|---|
| EfficientAD teacher ağırlıkları (`pretrained_teacher_small/medium.pth`) | Anomalib sürüm varlığı `efficientad_pretrained_weights.zip` | Donuk teacher (ADR-010) | Anomalib deposu Apache-2.0; ağırlıklar ImageNet üzerinde damıtılmış |
| Imagenette (`imagenette2`) | fast.ai | Yalnız EfficientAD ceza terimi; değerlendirilmez, dağıtılmaz | ImageNet alt kümesi; ticari olmayan araştırma koşulları |
| ResNet-18 ImageNet1K_V1 | torchvision | Drift için sabit encoder | torchvision (BSD-3) ağırlıkları; ImageNet koşulları |
| WideResNet-50-2 | timm / Anomalib | PatchCore backbone'u | ImageNet ön eğitimi |

Her koşu, kullanılan ağırlığın SHA-256'sını veya kimliğini `metrics.json` dosyasına yazar.
```

- [ ] **Step 8: Commit**

```bash
git add src/adapt_vision/vision tests/unit/test_efficientad_adapter.py docs/decisions/ADR-010-efficientad-training.md docs/data_card.md
git commit -m "feat(vision): EfficientAD adapter'ı, train içi quantile ve donuk teacher (PB-18, ADR-010)"
```

---

### Task 8: Klasik referans (PB-41)

**Files:**
- Create: `src/adapt_vision/vision/classic.py`
- Modify: `src/adapt_vision/domain/vision.py` (`ModelFamily`'ye `"classic"`), `schemas/model_version.schema.json` (yeniden üretim)
- Test: `tests/unit/test_classic_adapter.py`, `tests/unit/test_domain_vision.py` (ekleme)

**Interfaces:**
- Consumes: `resize_pad`, `gray_quality`, `QUALITY_FEATURES`, `FitReport`, `ModelOutput`
- Produces: `ClassicConfig(image_size=128, color_bins=16, gradient_bins=16, shrinkage=0.1)`, `classic_features(img, config) -> np.ndarray`, `ClassicAdapter(config, *, seed)`; `family="classic"`, `localizes=False`, `.fit`, `.predict`, `.save(path) -> sha256` ve `ClassicAdapter.load(path, *, seed)` sağlar. Bu modül torch'a bağımlı değildir.

- [ ] **Step 1: Write the failing tests**

`tests/unit/test_classic_adapter.py`:

```python
import numpy as np
import pytest

from adapt_vision.vision.classic import ClassicAdapter, ClassicConfig, classic_features

CFG = ClassicConfig(image_size=32)


def _normal(seed):
    rng = np.random.default_rng(seed)
    base = np.full((48, 80, 3), 120, dtype=np.int16)
    return np.clip(base + rng.integers(-6, 7, base.shape), 0, 255).astype(np.uint8)


def _defect(seed):
    img = _normal(seed)
    img[16:32, 50:66] = 255
    return img


@pytest.fixture
def fitted():
    model = ClassicAdapter(CFG, seed=0)
    report = model.fit([_normal(i) for i in range(12)])
    return model, report


def test_defect_scores_higher_and_map_is_constant(fitted):
    """needs §7.1: düşük maliyetli klasik kontrol; lokalizasyon üretmez."""
    model, report = fitted
    assert report.n_images == 12 and report.seconds >= 0
    normal, defect = model.predict([_normal(100), _defect(101)])
    assert defect.score > normal.score
    assert defect.anomaly_map.shape == (48, 80) and np.all(defect.anomaly_map == defect.score)
    assert model.localizes is False and model.family == "classic"


def test_features_are_fixed_length_and_deterministic():
    a = classic_features(_normal(0), CFG)
    assert a.shape == (3 * 16 + 16 + 4,) and np.array_equal(a, classic_features(_normal(0), CFG))


def test_save_load_roundtrip(fitted, tmp_path):
    model, _ = fitted
    sha = model.save(tmp_path / "classic.bin")
    loaded = ClassicAdapter.load(tmp_path / "classic.bin", seed=0)
    assert len(sha) == 64 and loaded.config == CFG
    assert loaded.predict([_defect(5)])[0].score == pytest.approx(
        model.predict([_defect(5)])[0].score)


def test_classic_validates_usage():
    with pytest.raises(ValueError):
        ClassicAdapter(CFG, seed=0).fit([_normal(0)])
    with pytest.raises(RuntimeError):
        ClassicAdapter(CFG, seed=0).predict([_normal(0)])
```

`tests/unit/test_domain_vision.py` sonuna ekle:

```python
def test_model_family_includes_classic_reference():
    """needs §7.1: klasik referans ayrı bir aile olarak kaydedilir."""
    mv = ModelVersion(id="m", run_id="r", family="classic", weights_uri=None, weights_sha256=None,
                      preprocessing={}, created_at=NOW)
    assert mv.family == "classic"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_classic_adapter.py tests/unit/test_domain_vision.py -q`
Expected: FAIL — `No module named 'adapt_vision.vision.classic'`; `family="classic"` ValidationError

- [ ] **Step 3: Extend `ModelFamily`** — `src/adapt_vision/domain/vision.py`

```python
ModelFamily = Literal["patchcore", "efficientad", "classic"]
```

Run: `uv run python scripts/export_schemas.py`
Expected: `schemas/model_version.schema.json` güncellenir.

- [ ] **Step 4: Write `src/adapt_vision/vision/classic.py`**

```python
"""Klasik referans (needs §7.1, SHOULD; PB-41): sabit görsel özellikler + Mahalanobis skoru.

DL katkısını göstermek için düşük maliyetli kontrol. Özellikler şunlardır: kanal başına renk
histogramı, gradyan büyüklüğü histogramı ve kalite ölçümleri. Kovaryans, izine orantılı birim
matrise doğru büzülür (`shrinkage`). Lokalizasyon üretmez (`localizes = False`): ısı haritası
sabit skordur ve piksel metriklerine girmez.
"""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image
from pydantic import Field

from adapt_vision.data.quality import QUALITY_FEATURES, gray_quality
from adapt_vision.data.transforms import ResizePadSpec, resize_pad
from adapt_vision.domain.base import DomainModel
from adapt_vision.storage.hashing import sha256_file
from adapt_vision.vision.base import FitReport, ModelOutput


class ClassicConfig(DomainModel):
    image_size: int = Field(default=128, ge=16)
    color_bins: int = Field(default=16, ge=2)
    gradient_bins: int = Field(default=16, ge=2)
    shrinkage: float = Field(default=0.1, ge=0, le=1)


def classic_features(img: np.ndarray, config: ClassicConfig) -> np.ndarray:
    padded, _ = resize_pad(Image.fromarray(img).convert("RGB"),
                           ResizePadSpec(target=config.image_size), is_mask=False)
    arr = np.asarray(padded, dtype=np.float64) / 255.0
    n = arr.shape[0] * arr.shape[1]
    color = [np.histogram(arr[..., c], bins=config.color_bins, range=(0.0, 1.0))[0]
             for c in range(3)]
    gy, gx = np.gradient(arr.mean(axis=2))
    grad = np.histogram(np.hypot(gx, gy), bins=config.gradient_bins, range=(0.0, 1.0))[0]
    q = gray_quality(np.asarray(padded.convert("L")))
    return np.concatenate([np.concatenate(color) / n, grad / n, [q[k] for k in QUALITY_FEATURES]])


class ClassicAdapter:
    family = "classic"
    localizes = False

    def __init__(self, config: ClassicConfig, *, seed: int) -> None:
        self.config, self.seed = config, seed  # yöntem deterministiktir; seed kayıt içindir
        self._state: dict[str, np.ndarray] | None = None

    def fit(self, images: Sequence[np.ndarray]) -> FitReport:
        if len(images) < 2:
            raise ValueError("klasik referans için en az iki normal görüntü gerekli")
        start = time.perf_counter()
        x = np.stack([classic_features(img, self.config) for img in images])
        mean = x.mean(axis=0)
        std = x.std(axis=0)
        std[std < 1e-12] = 1.0
        z = (x - mean) / std
        cov = np.cov(z, rowvar=False)
        d = cov.shape[0]
        lam = self.config.shrinkage
        cov = (1.0 - lam) * cov + lam * (np.trace(cov) / d) * np.eye(d)
        self._state = {"mean": mean, "std": std, "precision": np.linalg.pinv(cov)}
        return FitReport(n_images=len(images), seconds=time.perf_counter() - start)

    def _score(self, img: np.ndarray) -> float:
        assert self._state is not None
        z = (classic_features(img, self.config) - self._state["mean"]) / self._state["std"]
        return float(np.sqrt(max(float(z @ self._state["precision"] @ z), 0.0)))

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]:
        if self._state is None:
            raise RuntimeError("predict öncesi fit (veya load) gerekli")
        outputs = []
        for img in images:
            score = self._score(img)
            outputs.append(ModelOutput(score, np.full(img.shape[:2], score, dtype=np.float32)))
        return outputs

    def save(self, path: Path) -> str:
        if self._state is None:
            raise RuntimeError("kaydetmeden önce fit gerekli")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as fh:
            np.savez(fh, config=np.array(json.dumps(self.config.model_dump(mode="json"))),
                     **self._state)
        return sha256_file(path)

    @classmethod
    def load(cls, path: Path, *, seed: int) -> ClassicAdapter:
        with np.load(path, allow_pickle=False) as data:
            adapter = cls(ClassicConfig.model_validate_json(str(data["config"])), seed=seed)
            adapter._state = {k: data[k] for k in ("mean", "std", "precision")}
        return adapter
```

- [ ] **Step 5: Run tests**

Run: `uv run pytest tests/unit/test_classic_adapter.py tests/unit/test_domain_vision.py tests/contracts -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/adapt_vision/vision/classic.py src/adapt_vision/domain/vision.py schemas/model_version.schema.json tests/unit/test_classic_adapter.py tests/unit/test_domain_vision.py
git commit -m "feat(vision): klasik referans, sabit özellik + Mahalanobis (PB-41)"
```

---

### Task 9: Veri eylemleri için ön işleme (PB-23, birinci kısım)

**Files:**
- Create: `src/adapt_vision/data/preprocess.py`
- Test: `tests/unit/test_preprocess.py`

**Interfaces:**
- Consumes: `REFERENCE_SIDE` (Task 4)
- Produces: `PREPROCESS_VERSION = "preprocess_v1"`, `PreprocessConfig(illumination="none"|"gain_normalize"|"flatfield", augmentation="none"|"photometric", augment_copies=1)`, `normalize_illumination(img, method) -> np.ndarray`, `preprocess_eval(img, config) -> np.ndarray`, `augment_train(images, config, *, seed) -> list[np.ndarray]`, `preprocess_train(images, config, *, seed) -> list[np.ndarray]`. Augmentasyon önce, normalizasyon sonra uygulanır.

- [ ] **Step 1: Write the failing test** — `tests/unit/test_preprocess.py`

```python
import numpy as np
import pytest

from adapt_vision.data.corruptions import CorruptionKind, apply_corruption, dev_conditions
from adapt_vision.data.preprocess import (
    PreprocessConfig,
    augment_train,
    normalize_illumination,
    preprocess_eval,
    preprocess_train,
)


def _img(seed=0, value=None, shape=(64, 128)):
    if value is not None:
        return np.full((*shape, 3), value, dtype=np.uint8)
    return np.random.default_rng(seed).integers(40, 200, (*shape, 3), dtype=np.uint8)


def test_default_config_is_identity():
    imgs = [_img(0), _img(1)]
    assert np.array_equal(preprocess_eval(imgs[0], PreprocessConfig()), imgs[0])
    out = preprocess_train(imgs, PreprocessConfig(), seed=0)
    assert len(out) == 2 and all(np.array_equal(a, b) for a, b in zip(out, imgs, strict=True))


def test_gain_normalize_targets_mid_luma():
    dark = _img(value=60)
    out = normalize_illumination(dark, "gain_normalize")
    luma = out.astype(float) @ np.array([0.299, 0.587, 0.114])
    assert luma.mean() == pytest.approx(127.5, abs=1.0)


def test_flatfield_removes_lighting_ramp():
    """needs §11.1 D eylemi: önceden izinli ışık normalizasyonu."""
    ramp = next(c for c in dev_conditions() if c.kind is CorruptionKind.LIGHTING and c.severity == 2)
    lit = apply_corruption(_img(value=180), ramp)
    gap = lambda a: abs(a[:, -16:].mean() - a[:, :16].mean())  # noqa: E731
    assert gap(normalize_illumination(lit, "flatfield")) < 0.5 * gap(lit)
    with pytest.raises(ValueError):
        normalize_illumination(lit, "bogus")


def test_augmentation_adds_seeded_train_copies_only():
    imgs = [_img(0), _img(1), _img(2)]
    cfg = PreprocessConfig(augmentation="photometric", augment_copies=2)
    a = augment_train(imgs, cfg, seed=1)
    assert len(a) == 9 and all(np.array_equal(x, y) for x, y in zip(a[:3], imgs, strict=True))
    assert all(np.array_equal(x, y) for x, y in zip(a, augment_train(imgs, cfg, seed=1),
                                                     strict=True))
    assert not np.array_equal(a[3], augment_train(imgs, cfg, seed=2)[3])
    flat = augment_train([_img(value=150)], PreprocessConfig(augmentation="photometric"), seed=0)
    assert 0.79 * 150 <= flat[1].mean() <= 1.21 * 150  # kazanç 0,8–1,2


def test_preprocess_train_normalizes_after_augmentation():
    cfg = PreprocessConfig(illumination="gain_normalize", augmentation="photometric")
    out = preprocess_train([_img(value=60)], cfg, seed=0)
    lumas = [o.astype(float).mean() for o in out]
    assert all(lum == pytest.approx(127.5, abs=1.5) for lum in lumas)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_preprocess.py -q`
Expected: FAIL — `No module named 'adapt_vision.data.preprocess'`

- [ ] **Step 3: Write `src/adapt_vision/data/preprocess.py`**

```python
"""İzinli veri eylemleri için ön işleme (needs §11.1 'D — Veri', §12.4).

Işık normalizasyonu çıkarım ön işlemesidir. Train ve değerlendirme görüntülerine aynı biçimde
uygulanır ve aday pipeline'ın parçasıdır (needs §12.4). Augmentasyon yalnız train'e kopya ekler;
değerlendirme havuzu ve etiketleri değişmez. Augmentasyon önce, normalizasyon sonra uygulanır.
Böylece train dağılımı değerlendirme pipeline'ıyla aynı kalır. Augmentasyon aralıkları (küresel
kazanç 0,8–1,2, σ ≤ 0,75 @256 px) görülmemiş şiddete (3) ulaşmaz.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

import numpy as np
from PIL import Image, ImageFilter
from pydantic import Field
from scipy import ndimage

from adapt_vision.data.corruptions import REFERENCE_SIDE
from adapt_vision.domain.base import DomainModel

PREPROCESS_VERSION = "preprocess_v1"
TARGET_LUMA = 127.5
AUG_GAIN = (0.8, 1.2)
AUG_SIGMA_REF = (0.0, 0.75)
_LUMA = np.array([0.299, 0.587, 0.114])


class PreprocessConfig(DomainModel):
    illumination: Literal["none", "gain_normalize", "flatfield"] = "none"
    augmentation: Literal["none", "photometric"] = "none"
    augment_copies: int = Field(default=1, ge=1, le=4)


def _scale(img: np.ndarray, gain: np.ndarray | float) -> np.ndarray:
    return np.clip(np.rint(img.astype(np.float64) * gain), 0, 255).astype(np.uint8)


def normalize_illumination(img: np.ndarray, method: str) -> np.ndarray:
    if method == "none":
        return img
    luma = img.astype(np.float64) @ _LUMA
    if method == "gain_normalize":
        return _scale(img, TARGET_LUMA / max(float(luma.mean()), 1.0))
    if method == "flatfield":
        # düşük frekanslı aydınlatma alanı bölünür; ortalama parlaklık korunur
        background = ndimage.gaussian_filter(luma, sigma=max(img.shape[:2]) / 8, mode="nearest")
        gain = background.mean() / np.maximum(background, 1.0)
        return _scale(img, gain[..., None])
    raise ValueError(f"bilinmeyen ışık normalizasyonu: {method}")


def preprocess_eval(img: np.ndarray, config: PreprocessConfig) -> np.ndarray:
    return normalize_illumination(img, config.illumination)


def augment_train(
    images: Sequence[np.ndarray], config: PreprocessConfig, *, seed: int
) -> list[np.ndarray]:
    out = list(images)
    if config.augmentation == "none":
        return out
    rng = np.random.default_rng(seed)
    for _ in range(config.augment_copies):
        for img in images:
            jittered = _scale(img, rng.uniform(*AUG_GAIN))
            sigma = rng.uniform(*AUG_SIGMA_REF) * max(img.shape[:2]) / REFERENCE_SIDE
            if sigma > 0:
                jittered = np.asarray(Image.fromarray(jittered)
                                      .filter(ImageFilter.GaussianBlur(radius=sigma)))
            out.append(jittered)
    return out


def preprocess_train(
    images: Sequence[np.ndarray], config: PreprocessConfig, *, seed: int
) -> list[np.ndarray]:
    return [preprocess_eval(img, config) for img in augment_train(images, config, seed=seed)]
```

- [ ] **Step 4: Run tests**

Run: `uv run pytest tests/unit/test_preprocess.py -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/data/preprocess.py tests/unit/test_preprocess.py
git commit -m "feat(data): D eylemleri için ışık normalizasyonu ve train augmentasyonu (PB-23)"
```

---

### Task 10: Eylem kataloğu sözleşmesi ve katalog v1 (PB-23, ikinci kısım)

**Files:**
- Modify: `src/adapt_vision/domain/enums.py` (`ActionFamily`), `src/adapt_vision/contracts.py` (`action_catalog`)
- Create: `src/adapt_vision/domain/actions.py`, `src/adapt_vision/execution/catalog.py`
- Generated: `schemas/action_catalog.schema.json`
- Test: `tests/unit/test_actions.py`, `tests/unit/test_catalog.py`

**Interfaces:**
- Consumes: `BUDGET_KEYS` (Task 1), `ModelFamily` (Task 8), `PreprocessConfig` (Task 9)
- Produces:
  - Sözleşme: `ActionFamily` (`DATA="D"`, `MODEL="M"`, `ANALYSIS="A"`, `STOP="STOP"`), `ActionSpec(id, family, description, model_family=None, changes={}, expensive, upper_cost={})`, `ActionCatalog(version, actions, frozen_at=None, pilot_ref=None)`, `.get(action_id)`.
  - Sabitler: `CATALOG_VERSION = "actions_v1"`, `EAD_BASE_STEPS = 10_000`.
  - Yapılandırma: `ExperimentConfig(family, model: dict, preprocess: PreprocessConfig)` ve `.key() -> str`, `initial_config(family) -> ExperimentConfig`, `adapter_config(config)` (ilgili adapter config'i, tembel import).
  - Katalog fonksiyonları: `build_catalog_v1() -> ActionCatalog`, `applicable(action, family) -> bool`, `apply_action(config, action) -> ExperimentConfig`, `with_upper_costs(catalog, costs, *, safety=1.5) -> ActionCatalog`, `freeze(catalog, *, now, pilot_ref) -> ActionCatalog`, `catalog_sha256(catalog) -> str`.

- [ ] **Step 1: Write the failing tests**

`tests/unit/test_actions.py`:

```python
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
```

`tests/unit/test_catalog.py`:

```python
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
    build_catalog_v1,
    catalog_sha256,
    freeze,
    initial_config,
    with_upper_costs,
)

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_catalog_v1_covers_all_action_families():
    """needs §11.1: D, M, A ve Stop aileleri; M eylemleri bir model ailesine bağlı."""
    cat = build_catalog_v1()
    families = {a.family for a in cat.actions}
    assert families == set(ActionFamily) and cat.version == "actions_v1"
    assert all(a.model_family for a in cat.actions if a.family is ActionFamily.MODEL)
    assert all(not a.expensive for a in cat.actions if a.family is ActionFamily.ANALYSIS)
    assert catalog_sha256(cat) == catalog_sha256(build_catalog_v1())
    assert cat.frozen_at is None


def test_initial_configs_and_keys():
    pc, ead = initial_config("patchcore"), initial_config("efficientad")
    assert pc.model == {} and ead.model == {"train_steps": EAD_BASE_STEPS}
    assert pc.key() == initial_config("patchcore").key() and pc.key() != ead.key()


def test_applicability_follows_model_family():
    cat = build_catalog_v1()
    assert applicable(cat.get("m_pc_coreset_001"), "patchcore")
    assert not applicable(cat.get("m_pc_coreset_001"), "efficientad")
    assert applicable(cat.get("d_illum_gain"), "efficientad")
    assert not applicable(cat.get("a_quality_profile"), "patchcore")
    assert not applicable(cat.get("stop"), "patchcore")


def test_apply_action_changes_only_declared_fields():
    pytest.importorskip("anomalib")
    cat = build_catalog_v1()
    pc = initial_config("patchcore")
    m = apply_action(pc, cat.get("m_pc_coreset_001"))
    assert m.model == {"coreset_ratio": 0.01} and m.preprocess == pc.preprocess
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
    cat = build_catalog_v1()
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_actions.py tests/unit/test_catalog.py -q`
Expected: FAIL — `No module named 'adapt_vision.domain.actions'`

- [ ] **Step 3: Add `ActionFamily`** — `src/adapt_vision/domain/enums.py` sonuna:

```python
class ActionFamily(StrEnum):
    """needs §11.1 eylem aileleri."""

    DATA = "D"
    MODEL = "M"
    ANALYSIS = "A"
    STOP = "STOP"
```

- [ ] **Step 4: Write `src/adapt_vision/domain/actions.py`**

```python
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
```

- [ ] **Step 5: Write `src/adapt_vision/execution/catalog.py`**

```python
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

CATALOG_VERSION = "actions_v1"
EAD_BASE_STEPS = 10_000  # ADR-010; pilot adım eğrisine göre DEC-003'te dondurulur


class ExperimentConfig(DomainModel):
    family: ModelFamily
    model: dict[str, Any] = Field(default_factory=dict)  # adapter config alanları (varsayılandan fark)
    preprocess: PreprocessConfig = Field(default_factory=PreprocessConfig)

    def key(self) -> str:
        """Cache anahtarının yapılandırma parçası (needs §11.4)."""
        return sha256_json(self.model_dump(mode="json"))


_INITIAL_MODEL: dict[str, dict[str, Any]] = {
    "patchcore": {},  # Sprint 2 baseline varsayılanları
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


def build_catalog_v1() -> ActionCatalog:
    d, m, a = ActionFamily.DATA, ActionFamily.MODEL, ActionFamily.ANALYSIS
    actions = (
        ActionSpec(id="d_illum_gain", family=d, expensive=True,
                   description="Görüntü başına küresel parlaklık normalizasyonu (train + çıkarım)",
                   changes={"preprocess.illumination": "gain_normalize"}),
        ActionSpec(id="d_illum_flatfield", family=d, expensive=True,
                   description="Düşük frekanslı aydınlatma alanı düzeltmesi (flat-field)",
                   changes={"preprocess.illumination": "flatfield"}),
        ActionSpec(id="d_aug_photometric", family=d, expensive=True,
                   description="Train'e fotometrik augmentasyon kopyası (kazanç 0,8–1,2, hafif blur)",
                   changes={"preprocess.augmentation": "photometric"}),
        ActionSpec(id="d_resize_320", family=d, expensive=True,
                   description="Giriş çözünürlüğü 320 px (resize/pad seçimi)",
                   changes={"model.image_size": 320}),
        ActionSpec(id="m_pc_coreset_001", family=m, model_family="patchcore", expensive=True,
                   description="PatchCore coreset oranı 0,01", changes={"model.coreset_ratio": 0.01}),
        ActionSpec(id="m_pc_coreset_025", family=m, model_family="patchcore", expensive=True,
                   description="PatchCore coreset oranı 0,25", changes={"model.coreset_ratio": 0.25}),
        ActionSpec(id="m_pc_neighbors_3", family=m, model_family="patchcore", expensive=True,
                   description="PatchCore komşu sayısı 3", changes={"model.num_neighbors": 3}),
        ActionSpec(id="m_ead_medium", family=m, model_family="efficientad", expensive=True,
                   description="EfficientAD orta boy (M) ağ", changes={"model.model_size": "medium"}),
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
```

- [ ] **Step 6: Register the contract**

`src/adapt_vision/contracts.py`'ye `from adapt_vision.domain.actions import ActionCatalog` importunu ve `"action_catalog": ActionCatalog,` satırını ekle.

Run: `uv run python scripts/export_schemas.py`
Expected: `schemas\action_catalog.schema.json` oluşur.

- [ ] **Step 7: Run tests**

Run: `uv run pytest tests/unit/test_actions.py tests/unit/test_catalog.py tests/contracts -q && uv run pytest -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add src/adapt_vision/domain src/adapt_vision/execution/catalog.py src/adapt_vision/contracts.py schemas/action_catalog.schema.json tests/unit/test_actions.py tests/unit/test_catalog.py
git commit -m "feat(execution): dondurulabilir eylem kataloğu actions_v1 (PB-23)"
```

---
### Task 11: Deney koşucusu (PB-19/20/21/22 birleşimi)

**Files:**
- Create: `src/adapt_vision/execution/experiment.py`, `tests/integration/conftest.py`
- Modify: `tests/integration/test_baseline.py` (`contents` fixture'ı ortak conftest'e taşınır), `docs/superpowers/specs/2026-11-10-adapt-vision-design.md` (§2 katman notu)
- Test: `tests/integration/test_experiment.py`

**Interfaces:**
- Consumes: Task 1–10'un tüm çıktıları
- Produces:
  - `ModelAssets(teacher_dir: Path | None = None, penalty_paths: tuple[Path, ...] = ())`.
  - `image_files(directory) -> list[Path]`.
  - `build_model(config, *, seed, assets) -> AnomalyModel`.
  - `run_experiment(contents, *, category, config, seed, out_dir, conditions=(), assets=None, embedder=None, n_bootstrap=2000) -> dict`.
  - `run_or_resume(...)`: imzası `run_experiment` ile aynıdır. Aynı `config_key` ile `status="ok"` olan bir `metrics.json` zaten varsa onu yükler.
- Çıktı düzeni (`out_dir`):
  - `metrics.json`, `model.bin`, `model_version.json`, `quality_profile.csv`, `transform_runs.jsonl`;
  - koşul başına `conditions/<ad>/` altında `predictions.parquet`, `error_profile.csv`, `drift.csv`;
  - yalnız temiz koşulda `maps/` (256 px float16).
- `metrics.json` anahtarları:
  - kimlik ve sürüm: `run_id, status, category, family, seed, config, config_key, split_id, split_used, dataset_version, research_split_sha256, corruption_version, corruption_catalog_sha256, conditions`;
  - eğitim: `n_train, n_fit_images, n_dev, threshold, fit, weights_sha256, teacher_weights_sha256, penalty_images`;
  - sonuçlar: `results` ({koşul: metrikler}), `robustness_delta_auroc`, `drift`;
  - kaynak ve ortam: `resources`, `environment`, `started_at`.

- [ ] **Step 1: Move the shared fixture** — `tests/integration/conftest.py`

```python
from datetime import UTC, datetime

import pytest

from adapt_vision.data.bundle import build_research_bundle, extract_bundle
from adapt_vision.data.pipeline import PrepareConfig, prepare_mvtec

AT = datetime(2026, 11, 10, tzinfo=UTC)


@pytest.fixture
def contents(mvtec_settings, tmp_path):
    prepare_mvtec(mvtec_settings, PrepareConfig(
        categories=("bottle", "metal_nut"), archive_sha256="c" * 64, acquired_at=AT, seed=42,
        max_distance=4, split_id="split_b"), trace_id="t", now=AT)
    return extract_bundle(build_research_bundle(mvtec_settings, "split_b"), tmp_path / "bundle")
```

`tests/integration/test_baseline.py` içinden aynı `contents` fixture'ını ve yalnız onun kullandığı importları (`build_research_bundle`, `extract_bundle`, `PrepareConfig`, `prepare_mvtec`, `datetime/UTC`, `AT`) sil.

Run: `uv run pytest tests/integration/test_baseline.py -q`
Expected: PASS

- [ ] **Step 2: Write the failing test** — `tests/integration/test_experiment.py`

```python
import json

import pandas as pd
import pytest

from adapt_vision.data.corruptions import dev_conditions, heldout_conditions
from adapt_vision.data.preprocess import PreprocessConfig
from adapt_vision.domain.errors import SplitViolation
from adapt_vision.execution.catalog import ExperimentConfig, initial_config
from adapt_vision.execution.experiment import image_files, run_experiment, run_or_resume
from adapt_vision.vision.classic import ClassicAdapter
from tests.fixtures.synthetic import write_rgb

CLASSIC = ExperimentConfig(family="classic", model={"image_size": 32})
PATCHCORE = ExperimentConfig(family="patchcore", model={
    "backbone": "resnet18", "pre_trained": False, "image_size": 32, "coreset_ratio": 0.5,
    "batch_size": 4, "device": "cpu"})


def test_classic_run_covers_clean_and_dev_conditions(contents, tmp_path):
    """needs §12.2/§13: temiz + dev bozulma koşulları, maliyet, kalite ve drift kaydı."""
    out = tmp_path / "run"
    conds = dev_conditions()[:2]
    m = run_experiment(contents, category="bottle", config=CLASSIC, seed=0, out_dir=out,
                       conditions=conds, n_bootstrap=200)
    assert m["status"] == "ok" and m["split_used"] == "dev_search" and m["n_train"] == 3
    assert set(m["results"]) == {"clean", *(c.name for c in conds)}
    assert set(m["robustness_delta_auroc"]) == {c.name for c in conds}
    assert m["resources"]["device"] == "cpu" and m["resources"]["wall_seconds"] > 0
    assert set(m["drift"]["clean"]) == {"quality", "embedding"}
    assert m["drift"]["clean"]["embedding"] is None
    assert "pixel_auroc" not in m["results"]["clean"]  # klasik referans lokalize etmez
    saved = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert saved["run_id"] == m["run_id"] and saved["config_key"] == CLASSIC.key()
    runs = (out / "transform_runs.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(runs) == 2 * m["n_dev"]
    preds = pd.read_parquet(out / "conditions" / conds[0].name / "predictions.parquet")
    dev_confirm = set(contents.index[contents.index.split == "dev_confirm"].asset_id)
    assert dev_confirm.isdisjoint(preds.asset_id)  # needs §12.4
    profile = pd.read_csv(out / "quality_profile.csv")
    assert {"train_reference", "clean", conds[0].name} <= set(profile.condition)


def test_heldout_condition_is_rejected_before_any_work(contents, tmp_path):
    with pytest.raises(SplitViolation):
        run_experiment(contents, category="bottle", config=CLASSIC, seed=0,
                       out_dir=tmp_path / "x", conditions=heldout_conditions()[:1])
    assert not (tmp_path / "x").exists()
    with pytest.raises(ValueError, match="benzersiz"):
        run_experiment(contents, category="bottle", config=CLASSIC, seed=0,
                       out_dir=tmp_path / "y", conditions=(dev_conditions()[0],) * 2)


def test_failed_run_is_recorded_with_its_cost(contents, tmp_path, monkeypatch):
    """needs §11.4: başarısız koşu da gerçek maliyetiyle kaydedilir."""
    def boom(self, images):
        raise RuntimeError("fit çöktü")

    monkeypatch.setattr(ClassicAdapter, "fit", boom)
    out = tmp_path / "fail"
    with pytest.raises(RuntimeError):
        run_experiment(contents, category="bottle", config=CLASSIC, seed=0, out_dir=out)
    saved = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert saved["status"] == "failed" and saved["resources"]["failed"] is True
    assert "fit çöktü" in saved["error"]


def test_augmentation_only_grows_train_set(contents, tmp_path):
    cfg = ExperimentConfig(family="classic", model={"image_size": 32},
                           preprocess=PreprocessConfig(augmentation="photometric"))
    m = run_experiment(contents, category="bottle", config=cfg, seed=0, out_dir=tmp_path / "a",
                       n_bootstrap=100)
    assert m["n_fit_images"] == 2 * m["n_train"] and m["n_dev"] == len(
        contents.index[(contents.index.category == "bottle")
                       & (contents.index.split == "dev_search")])


def test_run_or_resume_skips_completed_runs(contents, tmp_path, monkeypatch):
    out = tmp_path / "resume"
    first = run_or_resume(contents, category="bottle", config=CLASSIC, seed=0, out_dir=out,
                          n_bootstrap=100)
    import adapt_vision.execution.experiment as exp

    monkeypatch.setattr(exp, "run_experiment", lambda *a, **k: pytest.fail("yeniden koştu"))
    again = run_or_resume(contents, category="bottle", config=CLASSIC, seed=0, out_dir=out,
                          n_bootstrap=100)
    assert again["run_id"] == first["run_id"]


def test_patchcore_run_reports_localization_and_threshold_transfer(contents, tmp_path):
    """needs §7.2/§13: eşik temiz dev_search'te seçilir; pixel-AUROC ve AUPRO raporlanır."""
    pytest.importorskip("anomalib")
    from adapt_vision.vision.embedding import ImageEmbedder

    out = tmp_path / "pc"
    cond = dev_conditions()[2]
    m = run_experiment(contents, category="bottle", config=PATCHCORE, seed=0, out_dir=out,
                       conditions=(cond,), n_bootstrap=100,
                       embedder=ImageEmbedder(pre_trained=False, image_size=32, device="cpu"))
    clean = m["results"]["clean"]
    assert 0.0 <= clean["pixel_auroc"] <= 1.0 and 0.0 <= clean["aupro"] <= 1.0
    assert clean["n_pixel_images"] == 2  # 3 dev görüntüsünden maskesiz kusurlu olan dışarıda
    assert m["results"][cond.name]["at_threshold"]["threshold"] == m["threshold"]
    assert m["drift"]["clean"]["embedding"]["status"] in {"insufficient_samples", "no_drift",
                                                          "drift"}
    assert any((out / "maps").iterdir())


def test_image_files_lists_images_case_insensitively(tmp_path):
    write_rgb(tmp_path / "a" / "x.JPEG")
    write_rgb(tmp_path / "b.png")
    (tmp_path / "note.txt").write_text("x", encoding="utf-8")
    assert [p.name for p in image_files(tmp_path)] == ["x.JPEG", "b.png"]
```

Not: `write_rgb` PNG yazar; uzantı yalnız dosya adıdır, `image_files` uzantıya bakar. Sıralama tam yola göredir: `a/x.JPEG` < `b.png`.

- [ ] **Step 3: Run test to verify it fails**

Run: `uv run pytest tests/integration/test_experiment.py -q`
Expected: FAIL — `No module named 'adapt_vision.execution.experiment'`

- [ ] **Step 4: Write `src/adapt_vision/execution/experiment.py`**

```python
"""Tek deney koşusu (needs §11.4 `run_isolated`, §12.2, §13).

Model train'de fit edilir. Değerlendirme dev_search'te, temiz koşulda ve dev bozulma
koşullarında yapılır. dev_confirm okunmaz; final test pakette yoktur; görülmemiş (heldout)
bozulmalar reddedilir. Eşik yalnız temiz dev_search'te seçilir ve bozulmuş koşullara aynen
uygulanır (needs §7.2). Bütün maliyet `ResourceMeter` ile ölçülür; başarısız koşu da maliyet
kaydı bırakır (needs §11.4). Saf metrik fonksiyonları `evaluation` paketinden gelir (spec §2 notu).
"""

from __future__ import annotations

import json
import math
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image

from adapt_vision.analysis.drift import DriftConfig, drift_summary, pca_features
from adapt_vision.analysis.error_profile import error_profile
from adapt_vision.analysis.quality_profile import quality_profile, quality_table
from adapt_vision.data.bundle import BundleContents
from adapt_vision.data.corruptions import (
    CORRUPTION_VERSION,
    CorruptionSpec,
    apply_corruption,
    catalog_sha256,
    corruption_run,
    require_dev,
)
from adapt_vision.data.preprocess import preprocess_eval, preprocess_train
from adapt_vision.data.quality import QUALITY_FEATURES
from adapt_vision.domain.enums import Split, TopLabel
from adapt_vision.domain.vision import ModelVersion
from adapt_vision.evaluation.bootstrap import group_bootstrap
from adapt_vision.evaluation.metrics import (
    average_precision,
    image_auroc,
    threshold_max_f1,
    threshold_metrics,
)
from adapt_vision.evaluation.pixel import aupro, pixel_auroc, to_eval_resolution
from adapt_vision.execution.catalog import ExperimentConfig, adapter_config
from adapt_vision.execution.environment import capture_environment
from adapt_vision.execution.resources import ResourceMeter
from adapt_vision.storage.atomic import json_bytes
from adapt_vision.storage.hashing import content_id
from adapt_vision.vision.base import load_rgb

IMAGE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png"})


@dataclass(frozen=True)
class ModelAssets:
    """Ağdan gelen, hash'i kaydedilen dış girdiler (ADR-010)."""

    teacher_dir: Path | None = None
    penalty_paths: tuple[Path, ...] = ()


def image_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.rglob("*")
                  if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)


def build_model(config: ExperimentConfig, *, seed: int, assets: ModelAssets):
    cfg = adapter_config(config)
    if config.family == "patchcore":
        from adapt_vision.vision.patchcore import PatchCoreAdapter

        return PatchCoreAdapter(cfg, seed=seed)
    if config.family == "efficientad":
        from adapt_vision.vision.efficientad import EfficientAdAdapter

        teacher = None
        if assets.teacher_dir is not None:
            teacher = assets.teacher_dir / f"pretrained_teacher_{cfg.model_size}.pth"
        return EfficientAdAdapter(cfg, seed=seed, teacher_weights=teacher,
                                  penalty_paths=assets.penalty_paths)
    from adapt_vision.vision.classic import ClassicAdapter

    return ClassicAdapter(cfg, seed=seed)


def _planned_device(config: ExperimentConfig) -> str:
    if config.family == "classic":
        return "cpu"
    name = str(config.model.get("device", "auto"))
    if name == "auto":
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    return "cuda" if name.startswith("cuda") else "cpu"


def _finite(obj: Any) -> Any:
    """JSON'a NaN/inf ve NumPy skaleri girmez (json_bytes allow_nan=False)."""
    if isinstance(obj, dict):
        return {k: _finite(v) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [_finite(v) for v in obj]
    if isinstance(obj, np.generic):
        obj = obj.item()
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def _mask_for(root: Path, row, shape: tuple[int, int]) -> np.ndarray | None:
    if row.top_label != TopLabel.ANOMALY.value:
        return np.zeros(shape, dtype=bool)
    if not isinstance(row.mask_uri, str):
        return None  # maskesiz kusur: piksel metriklerine girmez
    with Image.open(root / row.mask_uri) as m:
        return np.asarray(m.convert("L")) > 0


def _condition_metrics(labels, scores, groups, outputs, masks, threshold, localizes,
                       n_bootstrap, seed) -> dict[str, Any]:
    n_pos = int(labels.sum())
    res: dict[str, Any] = {"n_pos": n_pos, "n_neg": int(len(labels) - n_pos)}
    if n_pos and res["n_neg"]:
        res["image_auroc"] = image_auroc(labels, scores)
        res["image_auprc"] = average_precision(labels, scores)
        try:
            res["image_auroc_ci"] = group_bootstrap(labels, scores, groups, image_auroc,
                                                    n_resamples=n_bootstrap,
                                                    seed=seed).as_dict()
        except ValueError:
            res["image_auroc_ci"] = None
        if threshold is not None:
            res["at_threshold"] = threshold_metrics(labels, scores, threshold)
    else:
        res["image_auroc"] = None
        res["auroc_undefined_reason"] = f"tek sınıf (pozitif={n_pos}, negatif={res['n_neg']})"
    if localizes:
        keep = [i for i, m in enumerate(masks) if m is not None]
        ms = [to_eval_resolution(outputs[i].anomaly_map, nearest=False) for i in keep]
        ks = [to_eval_resolution(masks[i].astype(np.float32), nearest=True) > 0.5 for i in keep]
        if ks and any(k.any() for k in ks) and any((~k).any() for k in ks):
            res["pixel_auroc"] = pixel_auroc(ms, ks)
            res["aupro"] = aupro(ms, ks)
            res["n_pixel_images"] = len(keep)
    return res


def _embedding_drift(embedder, train_raw, imgs, ref_emb) -> dict[str, Any] | None:
    if embedder is None:
        return None
    ref, tgt = pca_features(ref_emb, embedder.embed(imgs))
    report = drift_summary(ref, tgt, list(ref.columns), DriftConfig())
    return {**report.as_dict(), "embedder": embedder.id}


def _run(contents, train, dev, config, seed, out_dir, conditions, assets, embedder,
         n_bootstrap, run_id, started) -> dict[str, Any]:
    model = build_model(config, seed=seed, assets=assets)
    train_raw = [load_rgb(contents.root / u) for u in train.raw_uri]
    fit_images = preprocess_train(train_raw, config.preprocess, seed=seed)
    fit = model.fit(fit_images)
    dev_raw = [load_rgb(contents.root / u) for u in dev.raw_uri]
    labels = (dev.top_label == TopLabel.ANOMALY.value).astype(int).to_numpy()
    group_of = {a.asset_id: a.group_id for a in contents.view.split.assignments}
    groups = dev.asset_id.map(group_of).tolist()
    masks = [_mask_for(contents.root, row, img.shape[:2])
             for row, img in zip(dev.itertuples(index=False), dev_raw, strict=True)]
    localizes = bool(getattr(model, "localizes", True))
    ref_quality = quality_table(zip(train.asset_id, train_raw, strict=True))
    ref_emb = embedder.embed(train_raw) if embedder is not None else None

    results: dict[str, Any] = {}
    drift: dict[str, Any] = {}
    profiles, runs = [], []
    threshold = None
    for spec in (None, *conditions):
        name = "clean" if spec is None else spec.name
        imgs = dev_raw if spec is None else [apply_corruption(im, spec) for im in dev_raw]
        if spec is not None:
            runs += [corruption_run(a, spec, now=started) for a in dev.asset_id]
        t0 = time.perf_counter()
        outputs = model.predict([preprocess_eval(im, config.preprocess) for im in imgs])
        predict_seconds = time.perf_counter() - t0
        scores = np.array([o.score for o in outputs])
        if spec is None and labels.min() != labels.max():
            threshold = threshold_max_f1(labels, scores)
        res = _condition_metrics(labels, scores, groups, outputs, masks, threshold, localizes,
                                 n_bootstrap, seed)
        res["predict_seconds"] = predict_seconds
        cond_dir = out_dir / "conditions" / name
        cond_dir.mkdir(parents=True, exist_ok=True)
        preds = dev[["asset_id", "category", "source_label"]].assign(
            label=labels, score=scores, condition=name)
        preds.to_parquet(cond_dir / "predictions.parquet", index=False)
        if threshold is not None:
            error_profile(preds, threshold).to_csv(cond_dir / "error_profile.csv", index=False)
        if spec is None and localizes:
            (out_dir / "maps").mkdir(exist_ok=True)
            for asset_id, out in zip(dev.asset_id, outputs, strict=True):
                small = to_eval_resolution(out.anomaly_map, nearest=False).astype(np.float16)
                np.save(out_dir / "maps" / f"{asset_id}.npy", small)
        quality = quality_table(zip(dev.asset_id, imgs, strict=True)).assign(condition=name)
        profiles.append(quality)
        q_report = drift_summary(ref_quality, quality, QUALITY_FEATURES, DriftConfig())
        q_report.features.to_csv(cond_dir / "drift.csv", index=False)
        drift[name] = {"quality": q_report.as_dict(),
                       "embedding": _embedding_drift(embedder, train_raw, imgs, ref_emb)}
        results[name] = res

    weights_sha = model.save(out_dir / "model.bin")
    reference = ref_quality.assign(condition="train_reference")
    quality_profile(pd.concat([reference, *profiles]), ["condition"]).to_csv(
        out_dir / "quality_profile.csv", index=False)
    with (out_dir / "transform_runs.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for run in runs:
            fh.write(json.dumps(run.model_dump(mode="json"), sort_keys=True) + "\n")
    clean = results["clean"].get("image_auroc")
    robustness = {n: (r["image_auroc"] - clean
                      if clean is not None and r.get("image_auroc") is not None else None)
                  for n, r in results.items() if n != "clean"}
    mv = ModelVersion(
        id=content_id("model", run_id), run_id=run_id, family=config.family,
        weights_uri="model.bin", weights_sha256=weights_sha,
        preprocessing={"transform": "resize_pad_v1",
                       "preprocess": config.preprocess.model_dump(mode="json",
                                                                  exclude={"schema_version"}),
                       **config.model},
        threshold=threshold, threshold_source="dev_search" if threshold is not None else None,
        created_at=started,
    )
    (out_dir / "model_version.json").write_bytes(json_bytes(mv.model_dump(mode="json")))
    return {
        "model_id": mv.id, "n_train": len(train), "n_fit_images": len(fit_images),
        "n_dev": len(dev), "threshold": threshold,
        "fit": {"seconds": fit.seconds, "memory_bank_size": fit.memory_bank_size,
                "train_steps": fit.train_steps, "final_loss": fit.final_loss},
        "weights_sha256": weights_sha,
        "teacher_weights_sha256": getattr(model, "teacher_weights_sha256", None),
        "penalty_images": len(assets.penalty_paths),
        "results": results, "robustness_delta_auroc": robustness, "drift": drift,
    }


def run_experiment(
    contents: BundleContents,
    *,
    category: str,
    config: ExperimentConfig,
    seed: int,
    out_dir: Path,
    conditions: Sequence[CorruptionSpec] = (),
    assets: ModelAssets | None = None,
    embedder=None,
    n_bootstrap: int = 2000,
) -> dict[str, Any]:
    for spec in conditions:
        require_dev(spec)
    names = [c.name for c in conditions]
    if len(set(names)) != len(names):
        raise ValueError("koşullar benzersiz olmalı")
    idx = contents.index[contents.index.category == category]
    train = idx[idx.split == Split.TRAIN.value].sort_values("asset_id")
    dev = idx[idx.split == Split.DEV_SEARCH.value].sort_values("asset_id")
    if train.empty or dev.empty:
        raise ValueError(f"{category}: train veya dev_search boş")
    split_id = contents.view.split.id
    run_id = content_id("run", split_id, category, config.key(), str(seed), catalog_sha256(),
                        ",".join(names))
    out_dir.mkdir(parents=True, exist_ok=True)
    started = datetime.now(UTC)
    base = {
        "run_id": run_id, "category": category, "family": config.family, "seed": seed,
        "config": config.model_dump(mode="json"), "config_key": config.key(),
        "split_id": split_id, "split_used": Split.DEV_SEARCH.value,
        "dataset_version": contents.manifest.manifest_id,
        "research_split_sha256": contents.view.full_split_sha256,
        "corruption_version": CORRUPTION_VERSION, "corruption_catalog_sha256": catalog_sha256(),
        "conditions": names, "started_at": started.isoformat(),
    }
    meter = ResourceMeter(device=_planned_device(config), storage_dir=out_dir)
    try:
        with meter:
            body = _run(contents, train, dev, config, seed, out_dir, conditions,
                        assets or ModelAssets(), embedder, n_bootstrap, run_id, started)
    except Exception as exc:
        failure = {**base, "status": "failed", "error": f"{type(exc).__name__}: {exc}",
                   "resources": meter.usage.model_dump(mode="json"),
                   "environment": capture_environment()}
        (out_dir / "metrics.json").write_bytes(json_bytes(_finite(failure)))
        raise
    metrics = _finite({**base, "status": "ok", **body,
                       "resources": meter.usage.model_dump(mode="json"),
                       "environment": capture_environment()})
    (out_dir / "metrics.json").write_bytes(json_bytes(metrics))
    return metrics


def run_or_resume(contents: BundleContents, *, config: ExperimentConfig, out_dir: Path,
                  **kwargs: Any) -> dict[str, Any]:
    """Colab kopmasında tamamlanan koşuları yeniden yapmaz (aynı config_key + status=ok)."""
    path = out_dir / "metrics.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved.get("status") == "ok" and saved.get("config_key") == config.key():
            return saved
    return run_experiment(contents, config=config, out_dir=out_dir, **kwargs)
```

Not: `ResourceMeter.__exit__` çalışmadan önce hata çıkarsa (örneğin `_planned_device` torch import hatası) `meter.usage` yoktur. Bu durum meter'a girilmeden önce oluşur ve `try` bloğunun dışındadır.

- [ ] **Step 5: Run tests**

Run: `uv run pytest tests/integration -q && uv run pytest -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 6: Note the layering exception in the spec**

`docs/superpowers/specs/2026-11-10-adapt-vision-design.md` §2'deki `**`evaluation/`**` satırının sonuna ekle:

> Metrik, piksel ve bootstrap modülleri saf fonksiyonlardır ve `execution/` tarafından da kullanılabilir (Sprint 2 `baseline.py`, Sprint 3 `experiment.py`). Yalnız `evaluation/final.py` en üst katmandadır ve import yasağı ona uygulanır.

- [ ] **Step 7: Commit**

```bash
git add src/adapt_vision/execution/experiment.py tests/integration docs/superpowers/specs/2026-11-10-adapt-vision-design.md
git commit -m "feat(execution): deney koşucusu: koşullu değerlendirme, kalite/drift, maliyet ve devam"
```

---

### Task 12: Pilot maliyet, katalog dondurma ve matris fizibilitesi (PB-23)

**Files:**
- Create: `src/adapt_vision/execution/pilot.py`, `src/adapt_vision/evaluation/feasibility.py`
- Test: `tests/unit/test_feasibility.py`, `tests/integration/test_pilot.py`

**Interfaces:**
- Consumes: `run_or_resume`, `ModelAssets` (Task 11); `ActionCatalog`, `apply_action`, `applicable`, `initial_config`, `with_upper_costs`, `freeze` (Task 10)
- Produces:
  - `PILOT_COLUMNS`.
  - `pilot_plan(catalog, families, ead_step_grid=()) -> list[tuple[str, str, ExperimentConfig]]`.
  - `run_pilot(contents, *, category, catalog, families, seed, out_dir, conditions=(), assets=None, embedder=None, ead_step_grid=(), n_bootstrap=500) -> pd.DataFrame`. Tabloyu `pilot_costs.csv` olarak da yazar.
  - `upper_costs_from_pilot(pilot, catalog) -> dict[str, dict[str, float]]`.
  - `freeze_from_pilot(catalog, pilot, *, now, pilot_ref, safety=1.5) -> ActionCatalog`.
  - `MatrixSpec(categories=3, seeds=3, target_conditions=4, policies=10, fits_per_run=8, families=("patchcore","efficientad"), gpu_budget_seconds_per_run=7200.0, safety=1.5)`.
  - `estimate_matrix(pilot, spec) -> pd.DataFrame`. Kolonlar: `family, experiment_upper_s, run_upper_gpu_h, budget_gpu_h, within_budget, max_fits_within_budget, runs, naive_total_gpu_h`.

- [ ] **Step 1: Write the failing tests**

`tests/unit/test_feasibility.py`:

```python
import pandas as pd
import pytest

from adapt_vision.evaluation.feasibility import MatrixSpec, estimate_matrix


def _pilot():
    return pd.DataFrame([
        {"family": "patchcore", "action_id": "baseline", "status": "ok", "gpu_seconds": 100.0,
         "wall_seconds": 110.0},
        {"family": "patchcore", "action_id": "m_pc_coreset_025", "status": "ok",
         "gpu_seconds": 200.0, "wall_seconds": 210.0},
        {"family": "efficientad", "action_id": "baseline", "status": "ok", "gpu_seconds": 400.0,
         "wall_seconds": 410.0},
        {"family": "efficientad", "action_id": "ead_steps_2500", "status": "ok",
         "gpu_seconds": 100.0, "wall_seconds": 100.0},
        {"family": "any", "action_id": "a_quality_profile", "status": "ok", "gpu_seconds": 0.0,
         "wall_seconds": 5.0},
    ])


def test_estimate_uses_worst_catalog_experiment_with_safety():
    """needs §12.2 / S3 çıkış kapısı: matris fizibilitesi pilot maliyetinden."""
    spec = MatrixSpec()
    est = estimate_matrix(_pilot(), spec).set_index("family")
    pc = est.loc["patchcore"]
    assert pc.experiment_upper_s == pytest.approx(300.0)  # max(100, 200) × 1,5
    assert pc.run_upper_gpu_h == pytest.approx(8 * 3 * 300.0 / 3600)
    assert pc.max_fits_within_budget == 8  # 7200 / (3 × 300)
    assert pc.runs == 10 * 4 * 3
    assert pc.naive_total_gpu_h == pytest.approx(120 * 8 * 3 * 300.0 / 3600)
    ead = est.loc["efficientad"]
    assert ead.experiment_upper_s == pytest.approx(600.0)  # adım ızgarası satırı hariç
    assert not bool(ead.within_budget) and ead.max_fits_within_budget == 4


def test_cpu_rows_fall_back_to_wall_seconds_and_missing_family_errors():
    pilot = pd.DataFrame([{"family": "patchcore", "action_id": "baseline", "status": "ok",
                           "gpu_seconds": 0.0, "wall_seconds": 50.0}])
    est = estimate_matrix(pilot, MatrixSpec(families=("patchcore",)))
    assert est.experiment_upper_s.iloc[0] == pytest.approx(75.0)
    with pytest.raises(ValueError, match="efficientad"):
        estimate_matrix(pilot, MatrixSpec())
```

`tests/integration/test_pilot.py`:

```python
from datetime import UTC, datetime

import pandas as pd
import pytest

from adapt_vision.domain.actions import ActionCatalog, ActionSpec
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.execution.catalog import build_catalog_v1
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_feasibility.py tests/integration/test_pilot.py -q`
Expected: FAIL — `No module named 'adapt_vision.evaluation.feasibility'`

- [ ] **Step 3: Write `src/adapt_vision/evaluation/feasibility.py`**

```python
"""Deney matrisi fizibilitesi (needs §12.2, §22 S3 çıkış kapısı).

Pilot maliyetinden önbelleksiz (naive) GPU-saat üst tahmini ve politika koşusu başına bütçe
uyumu hesaplanır. Ortak cache yöntemler arasında eşit uygulanır; bütçeden düşülen sanal
maliyeti değiştirmez (needs §11.4). Bu yüzden bütçe uyumu cache'siz maliyetle sınanır.
Deney maliyeti = bir `run_experiment` (fit + tüm dev koşullarında değerlendirme).
"""

from __future__ import annotations

import math

import pandas as pd
from pydantic import Field

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.vision import ModelFamily


class MatrixSpec(DomainModel):
    categories: int = Field(default=3, ge=1)
    seeds: int = Field(default=3, ge=1)
    target_conditions: int = Field(default=4, ge=1)  # temiz + 3 bozulma türü
    policies: int = Field(default=10, ge=1)  # E0–E4 + B1, B2, B3, B4, B6 (E3≡B0, E4≡B5)
    fits_per_run: int = Field(default=8, ge=1)
    families: tuple[ModelFamily, ...] = ("patchcore", "efficientad")
    gpu_budget_seconds_per_run: float = Field(default=7200.0, gt=0)
    safety: float = Field(default=1.5, ge=1)


def _experiment_upper(pilot: pd.DataFrame, family: str, safety: float) -> float:
    rows = pilot[(pilot.family == family) & ~pilot.action_id.str.startswith("ead_steps_")]
    if rows.empty:
        raise ValueError(f"pilot tablosunda {family} satırı yok")
    cost = rows.gpu_seconds.where(rows.gpu_seconds > 0, rows.wall_seconds)
    return float(cost.max()) * safety


def estimate_matrix(pilot: pd.DataFrame, spec: MatrixSpec) -> pd.DataFrame:
    runs = spec.policies * spec.target_conditions * spec.seeds
    rows = []
    for family in spec.families:
        upper = _experiment_upper(pilot, family, spec.safety)
        run_upper = spec.fits_per_run * spec.categories * upper
        rows.append({
            "family": family, "experiment_upper_s": upper, "run_upper_gpu_h": run_upper / 3600,
            "budget_gpu_h": spec.gpu_budget_seconds_per_run / 3600,
            "within_budget": run_upper <= spec.gpu_budget_seconds_per_run,
            "max_fits_within_budget": math.floor(
                spec.gpu_budget_seconds_per_run / (spec.categories * upper)),
            "runs": runs, "naive_total_gpu_h": runs * run_upper / 3600,
        })
    return pd.DataFrame(rows)
```

- [ ] **Step 4: Write `src/adapt_vision/execution/pilot.py`**

```python
"""Pilot maliyet ölçümü ve katalog dondurma (needs §11.1–11.3, §12.2; S3 çıkış kapısı).

Katalogdaki her uygulanabilir pahalı eylem, ailenin başlangıç yapılandırmasına tek başına
uygulanır ve pilot kategorisinde bir kez koşulur. EfficientAD için ayrıca bir adım ızgarası
koşulur (ADR-010). Pilotun amacı maliyet ölçümü ve fizibilitedir: katalog içeriği pilot
sonucuna göre değiştirilmez, yalnız maliyet üst tahminleri doldurulur. Başarısız koşular da
maliyete dahildir. Analiz eylemlerinin maliyeti doğrudan ölçülür.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from adapt_vision.analysis.drift import drift_summary
from adapt_vision.analysis.error_profile import error_profile
from adapt_vision.analysis.quality_profile import quality_profile, quality_table
from adapt_vision.data.bundle import BundleContents
from adapt_vision.data.corruptions import CorruptionSpec
from adapt_vision.data.quality import QUALITY_FEATURES
from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.enums import Split
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.execution import experiment
from adapt_vision.execution.catalog import (
    ExperimentConfig,
    applicable,
    apply_action,
    freeze,
    initial_config,
    with_upper_costs,
)
from adapt_vision.execution.resources import ResourceMeter
from adapt_vision.vision.base import load_rgb

PILOT_COLUMNS = ["family", "action_id", "config_key", "status", "gpu_seconds", "cpu_seconds",
                 "wall_seconds", "peak_vram_bytes", "storage_bytes", "fit_seconds",
                 "clean_auroc", "mean_dev_auroc"]
COST_KEYS = ("gpu_seconds", "cpu_seconds", "wall_seconds", "storage_bytes")


def pilot_plan(
    catalog: ActionCatalog, families: Sequence[ModelFamily], ead_step_grid: Sequence[int] = ()
) -> list[tuple[str, str, ExperimentConfig]]:
    plan: list[tuple[str, str, ExperimentConfig]] = []
    for family in families:
        base = initial_config(family)
        plan.append((family, "baseline", base))
        plan += [(family, a.id, apply_action(base, a)) for a in catalog.actions
                 if a.expensive and applicable(a, family)]
        if family == "efficientad":
            plan += [(family, f"ead_steps_{n}",
                      base.model_copy(update={"model": {**base.model, "train_steps": n}}))
                     for n in ead_step_grid]
    return plan


def _row(family: str, action_id: str, config_key: str, m: dict[str, Any]) -> dict[str, Any]:
    res = m.get("results", {})
    dev = [r["image_auroc"] for n, r in res.items()
           if n != "clean" and r.get("image_auroc") is not None]
    r = m["resources"]
    return {"family": family, "action_id": action_id, "config_key": config_key,
            "status": m["status"], **{k: r[k] for k in COST_KEYS},
            "peak_vram_bytes": r.get("peak_vram_bytes"),
            "fit_seconds": m.get("fit", {}).get("seconds"),
            "clean_auroc": res.get("clean", {}).get("image_auroc"),
            "mean_dev_auroc": sum(dev) / len(dev) if dev else None}


def _measured(action_id: str, work) -> dict[str, Any]:
    meter = ResourceMeter(device="cpu")
    with meter:
        work()
    u = meter.usage
    return {"family": "any", "action_id": action_id, "config_key": None, "status": "ok",
            **{k: getattr(u, k) for k in COST_KEYS}, "peak_vram_bytes": None,
            "fit_seconds": None, "clean_auroc": None, "mean_dev_auroc": None}


def run_pilot(
    contents: BundleContents,
    *,
    category: str,
    catalog: ActionCatalog,
    families: Sequence[ModelFamily],
    seed: int,
    out_dir: Path,
    conditions: Sequence[CorruptionSpec] = (),
    assets: experiment.ModelAssets | None = None,
    embedder=None,
    ead_step_grid: Sequence[int] = (),
    n_bootstrap: int = 500,
) -> pd.DataFrame:
    rows = []
    first_baseline: Path | None = None
    for family, action_id, config in pilot_plan(catalog, families, ead_step_grid):
        run_dir = out_dir / family / action_id
        try:
            m = experiment.run_or_resume(contents, category=category, config=config, seed=seed,
                                         out_dir=run_dir, conditions=conditions, assets=assets,
                                         embedder=embedder, n_bootstrap=n_bootstrap)
        except Exception:
            if not (run_dir / "metrics.json").exists():
                raise
            m = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
        rows.append(_row(family, action_id, config.key(), m))
        if action_id == "baseline" and first_baseline is None and m["status"] == "ok":
            first_baseline = run_dir

    idx = contents.index[contents.index.category == category]
    images = [(a, load_rgb(contents.root / u)) for a, u in
              zip(idx.asset_id, idx.raw_uri, strict=True)
              if a in set(idx[idx.split.isin([Split.TRAIN.value,
                                               Split.DEV_SEARCH.value])].asset_id)]

    def quality_work() -> None:
        table = quality_table(images)
        quality_profile(table)
        drift_summary(table, table, QUALITY_FEATURES)

    rows.append(_measured("a_quality_profile", quality_work))
    if first_baseline is not None:
        saved = json.loads((first_baseline / "metrics.json").read_text(encoding="utf-8"))
        preds = pd.read_parquet(first_baseline / "conditions" / "clean" / "predictions.parquet")
        if saved["threshold"] is not None:
            rows.append(_measured("a_error_subgroups",
                                  lambda: error_profile(preds, saved["threshold"])))
    table = pd.DataFrame(rows, columns=PILOT_COLUMNS)
    out_dir.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_dir / "pilot_costs.csv", index=False)
    return table


def upper_costs_from_pilot(
    pilot: pd.DataFrame, catalog: ActionCatalog
) -> dict[str, dict[str, float]]:
    """Ailelere göre en kötü ölçüm (başarısızlar dahil) = eylemin maliyet tabanı."""
    ids = {a.id for a in catalog.actions}
    costs: dict[str, dict[str, float]] = {}
    for action_id, rows in pilot[pilot.action_id.isin(ids)].groupby("action_id"):
        costs[str(action_id)] = {k: float(rows[k].max()) for k in COST_KEYS}
    return costs


def freeze_from_pilot(
    catalog: ActionCatalog, pilot: pd.DataFrame, *, now: datetime, pilot_ref: str,
    safety: float = 1.5,
) -> ActionCatalog:
    priced = with_upper_costs(catalog, upper_costs_from_pilot(pilot, catalog), safety=safety)
    return freeze(priced, now=now, pilot_ref=pilot_ref)
```

- [ ] **Step 5: Run tests**

Run: `uv run pytest tests/unit/test_feasibility.py tests/integration/test_pilot.py -q && uv run pytest -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/adapt_vision/execution/pilot.py src/adapt_vision/evaluation/feasibility.py tests/unit/test_feasibility.py tests/integration/test_pilot.py
git commit -m "feat(execution): pilot maliyet ölçümü, katalog dondurma ve matris fizibilitesi (PB-23)"
```

---

### Task 13: CLI komutları, Colab Sprint 3 notebook'u ve temiz klon doğrulaması

**Files:**
- Modify: `src/adapt_vision/interfaces/cli.py` (`experiment`, `feasibility`, `freeze-catalog`)
- Create: `scripts/colab_common.py`, `scripts/make_colab_sprint3.py`, `notebooks/colab_sprint3.ipynb` (üretilir)
- Modify: `scripts/make_colab_baseline.py` (ortak hücreleri `colab_common`'dan alır; üretilen notebook birebir aynı)
- Test: `tests/integration/test_cli.py` (ekleme)

**Interfaces:**
- Consumes: `run_experiment`, `ModelAssets`, `image_files`, `initial_config`, `estimate_matrix`, `MatrixSpec`, `freeze_from_pilot`, `build_catalog_v1`, `catalog_sha256`
- Produces:
  - `adapt experiment --bundle-dir D --category C --family F --out O [--seed N] [--dev-corruptions/--no-dev-corruptions] [--teacher-dir T] [--penalty-dir P]`;
  - `adapt feasibility --pilot-csv P`;
  - `adapt freeze-catalog --pilot-csv P --out O --pilot-ref R`.

- [ ] **Step 1: Write the failing test** — `tests/integration/test_cli.py` sonuna ekle

Dosyanın mevcut importlarından `CliRunner` ve `app` kullanılır. Yeni importları dosyanın başına ekle: `json`, `pandas as pd`, `build_research_bundle`, `extract_bundle`.

```python
def test_experiment_command_runs_classic_reference(contents, tmp_path):
    out = tmp_path / "exp"
    result = CliRunner().invoke(app, [
        "experiment", "--bundle-dir", str(contents.root.parent), "--category", "bottle",
        "--family", "classic", "--out", str(out), "--no-dev-corruptions"])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["family"] == "classic" and summary["conditions"] == ["clean"]
    assert (out / "metrics.json").is_file()


def test_feasibility_and_freeze_catalog_commands(tmp_path):
    rows = []
    for family in ("patchcore", "efficientad"):
        rows.append({"family": family, "action_id": "baseline", "status": "ok",
                     "gpu_seconds": 100.0, "cpu_seconds": 1.0, "wall_seconds": 110.0,
                     "storage_bytes": 10})
    from adapt_vision.execution.catalog import build_catalog_v1

    for action in build_catalog_v1().actions:
        rows.append({"family": "any", "action_id": action.id, "status": "ok",
                     "gpu_seconds": 10.0, "cpu_seconds": 1.0, "wall_seconds": 11.0,
                     "storage_bytes": 1})
    pilot = tmp_path / "pilot_costs.csv"
    pd.DataFrame(rows).to_csv(pilot, index=False)
    feas = CliRunner().invoke(app, ["feasibility", "--pilot-csv", str(pilot)])
    assert feas.exit_code == 0, feas.output and "patchcore" in feas.output
    out = tmp_path / "action_catalog_v1.json"
    frozen = CliRunner().invoke(app, ["freeze-catalog", "--pilot-csv", str(pilot), "--out",
                                      str(out), "--pilot-ref", "pilot_capsule_seed0"])
    assert frozen.exit_code == 0, frozen.output
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["frozen_at"] and data["pilot_ref"] == "pilot_capsule_seed0"
    assert len(frozen.output.strip().split()[-1]) == 64  # katalog SHA-256'sı yazdırılır
```

Not: `contents` fixture'ı Task 11'de `tests/integration/conftest.py`'ye taşındı. `contents.root`, açılmış paketin `raw/` dizinidir; `--bundle-dir` bunun üst dizinidir.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/integration/test_cli.py -q`
Expected: FAIL — `No such command 'experiment'`

- [ ] **Step 3: Add the commands** — `src/adapt_vision/interfaces/cli.py` sonuna

```python
@app.command("experiment")
def experiment_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    category: Annotated[str, typer.Option(help="Kategori")],
    family: Annotated[str, typer.Option(help="patchcore | efficientad | classic")],
    out: Annotated[Path, typer.Option(help="Çıktı dizini")],
    seed: Annotated[int, typer.Option(help="Model tohumu")] = 0,
    dev_corruptions: Annotated[bool, typer.Option(help="6 dev bozulma koşulu")] = True,
    teacher_dir: Annotated[Path | None, typer.Option(help="EfficientAD teacher dizini")] = None,
    penalty_dir: Annotated[Path | None, typer.Option(help="Imagenette ceza görüntüleri")] = None,
) -> None:
    """Tek deney: train'de fit, dev_search'te temiz + dev bozulma koşulları (needs §12.2)."""
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.data.corruptions import dev_conditions
    from adapt_vision.execution.catalog import initial_config
    from adapt_vision.execution.experiment import ModelAssets, image_files, run_experiment

    if family not in ("patchcore", "efficientad", "classic"):
        raise typer.BadParameter(f"bilinmeyen aile: {family}")
    assets = ModelAssets(teacher_dir=teacher_dir,
                         penalty_paths=tuple(image_files(penalty_dir)) if penalty_dir else ())
    m = run_experiment(open_bundle(bundle_dir), category=category, config=initial_config(family),
                       seed=seed, out_dir=out, assets=assets,
                       conditions=dev_conditions() if dev_corruptions else ())
    summary = {"category": m["category"], "family": m["family"],
               "conditions": list(m["results"]),
               "image_auroc": {n: r.get("image_auroc") for n, r in m["results"].items()},
               "resources": {k: m["resources"][k]
                             for k in ("device", "gpu_seconds", "cpu_seconds", "wall_seconds")}}
    typer.echo(json.dumps(summary, indent=2, ensure_ascii=False))


@app.command("feasibility")
def feasibility_cmd(
    pilot_csv: Annotated[Path, typer.Option(help="run_pilot çıktısı pilot_costs.csv")],
) -> None:
    """Deney matrisi fizibilitesi: koşu başına GPU-saat ve bütçe uyumu (S3 çıkış kapısı)."""
    import pandas as pd

    from adapt_vision.evaluation.feasibility import MatrixSpec, estimate_matrix

    typer.echo(estimate_matrix(pd.read_csv(pilot_csv), MatrixSpec()).to_markdown(index=False))


@app.command("freeze-catalog")
def freeze_catalog_cmd(
    pilot_csv: Annotated[Path, typer.Option(help="run_pilot çıktısı pilot_costs.csv")],
    out: Annotated[Path, typer.Option(help="Dondurulmuş katalog JSON yolu")],
    pilot_ref: Annotated[str, typer.Option(help="Pilot koşusu kimliği")],
) -> None:
    """Eylem kataloğu v1'i pilot maliyetiyle dondurur ve SHA-256'sını yazdırır (DEC-003)."""
    from datetime import UTC, datetime

    import pandas as pd

    from adapt_vision.execution.catalog import build_catalog_v1, catalog_sha256
    from adapt_vision.execution.pilot import freeze_from_pilot
    from adapt_vision.storage.atomic import json_bytes, write_bytes_atomic

    frozen = freeze_from_pilot(build_catalog_v1(), pd.read_csv(pilot_csv),
                               now=datetime.now(UTC), pilot_ref=pilot_ref)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_bytes_atomic(out, json_bytes(frozen.model_dump(mode="json")))
    typer.echo(f"{out} {catalog_sha256(frozen)}")
```

`cli.py` içinde `json` ve `Path` zaten import edilmiş. Edilmemişse ekle.

- [ ] **Step 4: Run tests**

Run: `uv run pytest tests/integration/test_cli.py -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 5: Extract shared Colab cells** — `scripts/colab_common.py`

`scripts/make_colab_baseline.py` içindeki `SETUP` ve `EXTRACT` dizgilerini **değiştirmeden** `scripts/colab_common.py`'ye taşı. Yeni dosyanın başına şu docstring'i koy: `"""Colab notebook'larının ortak hücreleri: temiz klon + kurulum, paket açma (ADR-003)."""`. `make_colab_baseline.py` bu iki dizgiyi `from colab_common import EXTRACT, SETUP` ile alır; betik `python scripts/...` ile çalıştığı için `scripts/` dizini `sys.path` üzerindedir.

Run: `uv run python scripts/make_colab_baseline.py && git diff --exit-code notebooks/colab_baseline.ipynb`
Expected: `colab_baseline.ipynb 5 hücre` yazılır ve diff çıkmaz (notebook birebir aynı).

- [ ] **Step 6: Write `scripts/make_colab_sprint3.py`**

```python
"""notebooks/colab_sprint3.ipynb dosyasını üretir (Sprint 3: ana koşular + pilot)."""

import json
from pathlib import Path

from colab_common import EXTRACT, SETUP

ASSETS = r'''import hashlib
import tarfile
import urllib.request
import zipfile

from adapt_vision.execution.experiment import ModelAssets, image_files
from adapt_vision.vision.embedding import ImageEmbedder

ASSET_DIR = Path("/content/assets")
ASSET_DIR.mkdir(exist_ok=True)
TEACHER_URL = ("https://github.com/open-edge-platform/anomalib/releases/download/"
               "efficientad_pretrained_weights/efficientad_pretrained_weights.zip")
IMAGENETTE_URL = "https://s3.amazonaws.com/fast-ai-imageclas/imagenette2.tgz"


def fetch(url, dest):
    if not dest.exists():
        urllib.request.urlretrieve(url, dest)
    return dest


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


with zipfile.ZipFile(fetch(TEACHER_URL, ASSET_DIR / "efficientad_weights.zip")) as zf:
    zf.extractall(ASSET_DIR)
TEACHER_DIR = next(ASSET_DIR.rglob("pretrained_teacher_small.pth")).parent
for size in ("small", "medium"):
    print("teacher", size, sha256(TEACHER_DIR / f"pretrained_teacher_{size}.pth"))
tgz = fetch(IMAGENETTE_URL, ASSET_DIR / "imagenette2.tgz")
if not (ASSET_DIR / "imagenette2").exists():
    with tarfile.open(tgz) as tf:
        tf.extractall(ASSET_DIR, filter="data")
PENALTY = image_files(ASSET_DIR / "imagenette2" / "train")
print("imagenette2.tgz", sha256(tgz), "· ceza görüntüsü:", len(PENALTY))
assets = ModelAssets(teacher_dir=TEACHER_DIR, penalty_paths=tuple(PENALTY))
embedder = ImageEmbedder(pre_trained=True)
'''

MAIN = r'''import json

import pandas as pd
import torch

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.execution.catalog import initial_config
from adapt_vision.execution.experiment import run_or_resume

assert torch.cuda.is_available(), "Runtime > Change runtime type > GPU seçin"
OUT = Path(DRIVE) / "runs" / "sprint3_main_seed0"
rows = []
for family in ("classic", "patchcore", "efficientad"):
    for category in ("tile", "capsule", "metal_nut"):
        m = run_or_resume(contents, category=category, config=initial_config(family), seed=0,
                          out_dir=OUT / family / category, conditions=dev_conditions(),
                          assets=assets, embedder=embedder)
        r = m["results"]
        ci = r["clean"].get("image_auroc_ci") or {}
        rows.append({
            "family": family, "category": category, "clean_auroc": r["clean"]["image_auroc"],
            "ci_low": ci.get("low"), "ci_high": ci.get("high"),
            "clean_auprc": r["clean"].get("image_auprc"),
            "pixel_auroc": r["clean"].get("pixel_auroc"), "aupro": r["clean"].get("aupro"),
            **{f"auroc_{n}": v["image_auroc"] for n, v in r.items() if n != "clean"},
            "gpu_s": m["resources"]["gpu_seconds"],
            "peak_vram_gb": (m["resources"]["peak_vram_bytes"] or 0) / 1e9,
        })
        print(family, category, "tamam:", round(r["clean"]["image_auroc"], 4))
main = pd.DataFrame(rows)
main.to_csv(OUT / "main_summary.csv", index=False)
main.round(4)
'''

PILOT = r'''from adapt_vision.evaluation.feasibility import MatrixSpec, estimate_matrix
from adapt_vision.execution.catalog import build_catalog_v1
from adapt_vision.execution.pilot import run_pilot

PILOT_OUT = Path(DRIVE) / "runs" / "sprint3_pilot_capsule_seed0"
pilot = run_pilot(contents, category="capsule", catalog=build_catalog_v1(),
                  families=("patchcore", "efficientad"), seed=0, out_dir=PILOT_OUT,
                  conditions=dev_conditions(), assets=assets, embedder=embedder,
                  ead_step_grid=(2500, 5000))
print(estimate_matrix(pilot, MatrixSpec()).round(3).to_string())
pilot.round(4)
'''

cells = [
    ("markdown", """# ADAPT-Vision AI — Sprint 3: model aileleri, bozulmalar ve pilot (dev_search)

**Ne yapar:**
1. Paketi açar ve hash'lerini doğrular.
2. EfficientAD teacher ağırlıklarını ve Imagenette ceza görüntülerini indirir; SHA-256'larını yazdırır.
3. **Ana koşular:** klasik referans, PatchCore ve EfficientAD × 3 kategori. Her koşu temiz koşulu ve 6 dev bozulma koşulunu kapsar.
4. **Pilot:** capsule'da katalogdaki her pahalı eylem bir kez koşulur, ayrıca EfficientAD adım ızgarası ölçülür. Ardından matris fizibilitesi hesaplanır.

- Yalnız `dev_search` kullanılır. `dev_confirm` ve görülmemiş şiddet (3) kullanılmaz (needs §12.4).
- Oturum koparsa **Run all** yeniden çalıştırılabilir: tamamlanan koşular Drive'dan yüklenir.
- Süre tahmini: ana koşular ~45 dk, pilot ~1,5 saat (T4).

**Önkoşul:** `research_split_mvtec3_v1.zip` → Drive `adapt-vision/bundles/`. **Çalışma zamanı:** T4 GPU.
"""),
    ("code", SETUP),
    ("code", EXTRACT),
    ("code", ASSETS),
    ("code", MAIN),
    ("code", PILOT),
    ("markdown", """## Sonraki adım

Claude'a şunları iletin:
1. Ana tablo (`main_summary.csv`);
2. Fizibilite tablosu;
3. Pilot tablosu (`sprint3_pilot_capsule_seed0/pilot_costs.csv`);
4. ASSETS hücresinin yazdırdığı SHA-256 satırları.

Bunlarla DEC-003 (katalog dondurma, bütçe, toleranslar) yazılacak.
"""),
]


def _cell(i: int, kind: str, src: str) -> dict:
    cell = {"cell_type": kind, "id": f"cell-{i}", "metadata": {},
            "source": src.strip("\n").splitlines(keepends=True)}
    if kind == "code":
        cell.update(execution_count=None, outputs=[])
    return cell


if __name__ == "__main__":
    for kind, src in cells:
        if kind == "code":
            compile(src, "cell", "exec")  # sözdizimi hatalı notebook üretilmez
    nb = {"cells": [_cell(i, k, s) for i, (k, s) in enumerate(cells)],
          "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                       "kernelspec": {"display_name": "Python 3", "name": "python3"},
                       "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    out = Path(__file__).resolve().parents[1] / "notebooks" / "colab_sprint3.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                   newline="\n")
    print(out.name, len(nb["cells"]), "hücre")
```

`SETUP` hücresindeki `required` modül listesine şunları ekle: `"adapt_vision.execution.experiment"`, `"adapt_vision.vision.efficientad"`, `"adapt_vision.execution.pilot"`. Değişiklik `colab_common.py` içinde yapılır; baseline notebook'u da yeniden üretilir ve commit'lenir.

Run: `uv run python scripts/make_colab_sprint3.py && uv run python scripts/make_colab_baseline.py`
Expected: `colab_sprint3.ipynb 7 hücre`, `colab_baseline.ipynb 5 hücre`

- [ ] **Step 7: Clean clone verification (DoD)**

```bash
TMP=$(mktemp -d)
git stash -u -q || true   # commit edilmemiş değişiklik varsa önce commit et; bu yalnız güvence
git clone -q . "$TMP/repo"
cd "$TMP/repo"
UV_PROJECT_ENVIRONMENT="$TMP/venv" uv sync -q --all-extras --no-editable
UV_PROJECT_ENVIRONMENT="$TMP/venv" uv run --no-sync python -c "import pkgutil, importlib, adapt_vision; [importlib.import_module(m.name) for m in pkgutil.walk_packages(adapt_vision.__path__, 'adapt_vision.')]; print('import ok')"
UV_PROJECT_ENVIRONMENT="$TMP/venv" uv run --no-sync pytest -q
```

Bu adımdan önce Step 1–6'yı commit et (Step 8). Doğrulama commit edilmiş ağaç üzerinde yapılır. `git stash` satırını yalnız gerekiyorsa kullan.

Expected: `import ok`; testler yerel sayıyla aynı sayıda geçer.

- [ ] **Step 8: Commit and push**

```bash
git add src/adapt_vision/interfaces/cli.py scripts notebooks tests/integration/test_cli.py
git commit -m "feat(cli): experiment/feasibility/freeze-catalog komutları; Colab Sprint 3 notebook'u"
git push origin main
```

Push sonrası temiz klon doğrulamasını (Step 7) çalıştır ve sonucu review'a yaz.

---

### Task 14: Colab koşusu, DEC-003 ve sprint kapanışı (PO aksiyonu + belge)

Bu task Product Owner'ın Colab koşusuna bağlıdır. Kod içermez; yalnız sonuçlara dayanan kararlar ve belgeler yazılır.

- [ ] **Step 1 (PO):** Colab'da `notebooks/colab_sprint3.ipynb` dosyasını T4 GPU'da **Run all** ile çalıştır. Şunları ilet: ana tablo, fizibilite tablosu, pilot tablosu (`pilot_costs.csv`) ve SHA-256 satırları. Tablolarda yalnız `dev_search` verisi vardır; paylaşmak güvenlidir.

- [ ] **Step 2: Write `docs/scrum/sprint-3/main_results.md`**

Ana tabloyu aile × kategori biçiminde yaz. Her hücrede temiz AUROC [%95 GA], AUPRC, pixel-AUROC ve AUPRO bulunur. Bozulma başına AUROC değeri ve temiz koşula göre farkı, GPU-saniye ve VRAM de tabloya girer. Başlığa "yalnız dev_search, geliştirme sonucu" uyarısını koy. Belgede şunları yorumla:
- klasik referansın DL ailelerine göre farkı (needs §7.1);
- her bozulma türü ve şiddetteki düşüş (RQ5);
- kalite drift'inin bozulma koşullarını yakalayıp yakalamadığı (needs §13 "Veri kalite aracı");
- az örnekli alt grup uyarıları.

- [ ] **Step 3: Freeze the catalog**

Pilot CSV'yi `docs/scrum/sprint-3/pilot_costs.csv` olarak depoya ekle. Bu dosyada yalnız maliyet ve dev metrikleri vardır.

Run: `uv run adapt freeze-catalog --pilot-csv docs/scrum/sprint-3/pilot_costs.csv --out configs/action_catalog_v1.json --pilot-ref sprint3_pilot_capsule_seed0`
Expected: `configs/action_catalog_v1.json <sha256>`

Run: `uv run adapt feasibility --pilot-csv docs/scrum/sprint-3/pilot_costs.csv`

- [ ] **Step 4: Write `docs/decisions/DEC-003-catalog-budget-tolerances.md`**

Belge şunları içerir:
1. **Katalog:** Dondurulmuş katalog dosyası, SHA-256'sı ve pilot referansı. İçerik pilottan önce yazılmıştır; pilot yalnız maliyeti doldurur.
2. **EfficientAD adım sayısı:** 2 500 / 5 000 / 10 000 / 20 000 adımlık kalite–maliyet eğrisinden seçilen değer. `EAD_BASE_STEPS` değişirse katalog yeniden dondurulur ve bu gerekçe yazılır.
3. **Bütçe:** Politika/koşul/tekrar başına GPU bütçesi ve pahalı fit sınırı. Kaynak fizibilite tablosudur (`max_fits_within_budget`, `within_budget`).
4. **Toleranslar:**
   - minimum geliştirme kazanımı 0,005 AUROC;
   - temiz koşul gerileme toleransı ≤ 0,01;
   - lokalizasyon koruması (AUPRO düşüşü ≤ 0,02 önerilir);
   - ardışık kazanımsız deney sonrası durma: 3.

   Bu değerler pilotta görülen seed/örneklem gürültüsüyle karşılaştırılıp gerekçelendirilir.
5. **Matris fizibilitesi:** Naive toplam GPU-saat ve kapsam azaltma kararı. Örnekler: politikaların tek kategoride doğrulanması (needs §12.2) ve EfficientAD'nin hangi eksenlerde koşacağı.
6. **Token bütçesi:** Ajanlar Sprint 4'te ölçüleceği için bu karar ertelenir; gerekçesi yazılır.

- [ ] **Step 5: Update `docs/protocol.md` §4**

"Karar sprinti S3" olan satırlara DEC-003 değerlerini ve DEC-003 bağlantısını yaz.

- [ ] **Step 6: Sprint closing**

- `docs/scrum/sprint-3/review.md` dosyasını yaz: tamamlanan maddeler, kalite ölçümleri, Colab sonuç özeti, temiz klon doğrulaması.
- `graphify update .` çalıştır ve grafik özetini review'a ekle.
- `docs/scrum/sprint-3/retro.md` dosyasını yaz.
- `product_backlog.md` içinde PB-18…23 ve PB-41 durumlarını güncelle.
- Commit et, `sprint-3` tag'i oluştur ve push et.

---

## Self-Review

**1. Kapsam (spec §6 S3 satırı ve backlog):**

| Madde | Task |
|---|---|
| EfficientAD (PB-18) | 7 |
| Metrikler (PB-19) | 2–3 |
| Kaynak ölçer (PB-20) | 1 |
| Bozulma düzeneği (PB-21) | 4 |
| Kalite profili ve drift (PB-22) | 5–6 |
| Eylem kataloğu + pilot maliyet (PB-23) | 9–10, 12 |
| Klasik referans (PB-41) | 8 |
| Matris fizibilitesi | 12, 14 |
| Katalog/bütçe/tolerans kararı | 14 (DEC-003) |

needs §13 için:
- dayanıklılık: temiz/bozulmuş farkı (Task 11 `robustness_delta_auroc`);
- veri kalite aracı: blur enjeksiyonu → drift (Task 5 testi ve Task 11 koşu kaydı);
- lokalizasyon: pixel-AUROC ve AUPRO (Task 2, 11).

**2. Yer tutucu taraması:** Task 14 sonuçlara bağlıdır ve kasıtlı olarak sayı içermez; kod adımlarının hepsinde tam kod vardır.

**3. Tip tutarlılığı:**

| Ad | Tanımlandığı task | Kullanıldığı task |
|---|---|---|
| `ExperimentConfig.key()` | 10 | 11, 12 |
| `ModelAssets.teacher_dir` | 11 | 13 (notebook) |
| `FitReport` alanları | 7 | 11 |
| `localizes` | 7 (`PatchCore`, `EfficientAD`) | 8 (`Classic`), 11 |
| `catalog_sha256()` (bozulma kataloğu) | 4 (`data/corruptions.py`) | — |
| `catalog_sha256(catalog)` (eylem kataloğu) | 10 (`execution/catalog.py`) | — |

İki `catalog_sha256` farklı modüllerdedir; Task 11 yalnız `data.corruptions` sürümünü import eder.
