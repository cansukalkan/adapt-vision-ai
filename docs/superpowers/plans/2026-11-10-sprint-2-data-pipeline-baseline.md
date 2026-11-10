# Sprint 2 — Veri Pipeline'ı ve PatchCore Baseline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Seçilen üç MVTec AD kategorisini (tile, capsule, metal_nut) idempotent biçimde almak, doğrulamak, tekrarlardan arındırıp grup bazlı ve kilitli bir split'e ayırmak, araştırma paketini Colab'a hazırlamak ve PatchCore ile ilk `dev_search` baseline'ı ve hata profilini üretmek.

**Architecture:** Sprint 1 çekirdeği üzerine `data/` altında tek sorumluluklu modüller (ingest → validate → dedup → split → split_lock → transforms → publish → pipeline/bundle). Final test üyeliği yalnız `ADAPT_FINAL_ROOT` altındaki tam split dosyasında bulunur; araştırma tarafı final kimliklerini hiç görmeyen `ResearchSplitView` ile çalışır. Görsel model `vision/` içinde `AnomalyModel` protokolünün arkasındaki Anomalib adapter'ıdır (ADR-001); GPU işleri Colab'da `scripts/run_baseline.py` ile koşar.

**Tech Stack:** Python 3.12, Pydantic 2, NumPy 2.5 (`np.bitwise_count`), Pandas 3, Pillow 13, PyArrow (Parquet), SQLite; `vision` extra: torch, torchvision, anomalib (CPU yerelde, GPU Colab'da).

**Spec:** `docs/superpowers/specs/2026-11-10-adapt-vision-design.md` · Gereksinimler: `needs.md` · Kararlar: `docs/decisions/`

## Global Constraints

- Sprint 1 Global Constraints aynen geçerli (domain modelleri `extra="forbid"`, `frozen=True`; UTC; hata kodları; etiket ve split sözlükleri).
- Ham alan (`ADAPT_DATA_ROOT/raw`) **asla** değiştirilmez, taşınmaz veya yeniden yazılmaz; yalnız okunur (needs §6.2).
- Final test asset kimlikleri `ADAPT_DATA_ROOT` altındaki hiçbir *türetilmiş* dosyaya (split görünümü, araştırma indeksi, araştırma manifesti, bundle) yazılmaz. Tam split yalnız `ADAPT_FINAL_ROOT/splits/` altındadır.
- Kimlikler içerikten/yoldan deterministik türetilir (`content_id`); aynı girdiyle ikinci çalıştırma yeni kayıt yaratmaz (needs §6.2 idempotency).
- Split oranları ve tekrar eşiği model sonucu görülmeden DEC-002'de dondurulur.
- Her komut: `export UV_PROJECT_ENVIRONMENT="C:/Users/cansu/.venvs/adapt-vision" VIRTUAL_ENV=` sonrası `uv run ...`.
- Her task sonunda `uv run ruff check .` ve `uv run pytest -q` (Sprint 1 retro aksiyonu 4).

## Dosya haritası

| Dosya | Sorumluluk |
|---|---|
| `storage/atomic.py` | Atomik + idempotent bayt yazımı, kanonik JSON baytları (manifest ve split dosyaları ortak kullanır) |
| `storage/metadata.py` (değişir) | annotations, quality_issues, transform_runs, dataset_versions tabloları; `transaction()` |
| `domain/data.py` (değişir) | `Annotation.source_label`, `ResearchSplitView` |
| `domain/vision.py` | `ModelVersion`, `Prediction` |
| `data/ingest_mvtec.py` | Lisans kontrolü, hash'leme, Asset/Annotation kaydı, ham manifest, indeks |
| `data/validate.py` | Bütünlük (decode, hash, boyut, mod, maske) ve görsel ölçümler; karantina kümesi |
| `data/dedup.py` | dHash + Hamming, exact/near tekrar grupları |
| `data/split.py` | Grup bazlı, tabakalı, deterministik split |
| `data/split_lock.py` | Tam split'i final köküne, araştırma görünümünü veri köküne kilitleme/yükleme |
| `data/split_guard.py` (değişir) | Bilinmeyen varlığı da `SPLIT_VIOLATION` sayar |
| `data/transforms.py` | resize+pad, orijinal koordinata geri eşleme, `TransformRun`, lineage |
| `data/publish.py` | `DatasetVersion` yayımı |
| `data/pipeline.py` | Uçtan uca `prepare_mvtec` + raporlar |
| `data/bundle.py` | Colab araştırma paketi (zip) oluşturma/açma/doğrulama |
| `evaluation/metrics.py` | image-AUROC, max-F1 eşiği, karışıklık sayıları |
| `analysis/error_profile.py` | FP/FN alt grup profili |
| `vision/base.py`, `vision/patchcore.py` | `AnomalyModel` protokolü, Anomalib PatchCore adapter'ı |
| `scripts/run_baseline.py`, `notebooks/colab_baseline.ipynb` | Colab baseline koşusu |

---

### Task 1: Atomik yazım, depo genişletmesi ve yeni sözleşmeler

**Files:**
- Create: `src/adapt_vision/storage/atomic.py`, `src/adapt_vision/domain/vision.py`
- Modify: `src/adapt_vision/storage/manifest.py` (atomik yazımı `atomic.py`'ye devreder), `src/adapt_vision/storage/metadata.py`, `src/adapt_vision/domain/data.py`, `src/adapt_vision/contracts.py`, `schemas/` (yeniden üretilir)
- Test: `tests/unit/test_atomic.py`, `tests/unit/test_metadata_store.py` (ekleme), `tests/unit/test_domain_data.py` (ekleme), `tests/unit/test_domain_vision.py`

**Interfaces:**
- Produces: `write_bytes_atomic(path: Path, data: bytes) -> str`, `json_bytes(payload: Any) -> bytes`; `MetadataStore.transaction()` (context manager), `put_annotation/annotations_for(asset_id)`, `put_quality_issue/quality_issues(asset_id=None)`, `put_transform_run/get_transform_run`, `put_dataset_version/get_dataset_version`, `all_assets()`; `Annotation.source_label: str | None`; `ResearchSplitView(split: SplitVersion, full_split_sha256: Sha256)`; `ModelVersion`, `Prediction`.

- [ ] **Step 1: Başarısız testleri yaz**

`tests/unit/test_atomic.py`:
```python
import pytest

from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.atomic import json_bytes, write_bytes_atomic
from adapt_vision.storage.hashing import sha256_bytes


def test_write_bytes_atomic_is_idempotent_and_conflict_safe(tmp_path):
    out = tmp_path / "a" / "x.json"
    digest = write_bytes_atomic(out, b"one")
    assert digest == sha256_bytes(b"one") and out.read_bytes() == b"one"
    assert write_bytes_atomic(out, b"one") == digest
    with pytest.raises(IdempotencyConflict):
        write_bytes_atomic(out, b"two")
    assert list(out.parent.glob("*.tmp")) == []


def test_json_bytes_is_canonical_and_newline_terminated():
    assert json_bytes({"b": 1, "a": "ç"}) == '{\n  "a": "ç",\n  "b": 1\n}\n'.encode("utf-8")
```

`tests/unit/test_domain_vision.py`:
```python
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.domain.vision import ModelVersion, Prediction

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_model_version_records_preprocessing_and_threshold_source():
    mv = ModelVersion(id="model_1", run_id="run_1", family="patchcore", weights_uri=None,
                      weights_sha256=None, preprocessing={"image_size": 256}, created_at=NOW)
    assert mv.threshold is None and mv.threshold_source is None
    with pytest.raises(ValidationError):
        ModelVersion(id="m", run_id="r", family="unknown_family", weights_uri=None,
                     weights_sha256=None, preprocessing={}, created_at=NOW)
    with pytest.raises(ValidationError, match="threshold"):
        ModelVersion(id="m", run_id="r", family="patchcore", weights_uri=None, weights_sha256=None,
                     preprocessing={}, threshold=0.5, created_at=NOW)


def test_prediction_abstention_requires_reason():
    Prediction(id="p1", asset_id="img_1", model_id="model_1", score=0.7, map_uri="maps/p1.npy")
    with pytest.raises(ValidationError, match="abstention"):
        Prediction(id="p1", asset_id="img_1", model_id="m", score=0.1, map_uri=None, abstention=True)
```

`tests/unit/test_domain_data.py` sonuna ekle:
```python
from adapt_vision.domain.data import ResearchSplitView


def test_annotation_keeps_source_label():
    assert _annotation(source_label="crack").source_label == "crack"
    assert _annotation().source_label is None


def test_research_view_cannot_contain_final_test():
    ok = _split([SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN)])
    ResearchSplitView(split=ok, full_split_sha256=SHA)
    bad = _split([SplitAssignment(asset_id="a2", group_id="g2", split=Split.FINAL_TEST)])
    with pytest.raises(ValidationError, match="final_test"):
        ResearchSplitView(split=bad, full_split_sha256=SHA)
```

`tests/unit/test_metadata_store.py` sonuna ekle:
```python
from adapt_vision.domain.data import Annotation, DatasetVersion, QualityIssue
from adapt_vision.domain.enums import AnnotationStatus, Disposition, Severity, TopLabel


def _ann(asset_id="img_1"):
    return Annotation(id=f"ann_{asset_id}", asset_id=asset_id, top_label=TopLabel.NORMAL,
                      mask_available=False, annotator="mvtec", guideline_version="g",
                      status=AnnotationStatus.VERIFIED, label_source="dataset_official",
                      created_at=NOW)


def test_annotations_quality_issues_and_dataset_versions(store):
    store.put_source(SRC)
    store.put_asset(_asset("img_1"))
    assert store.put_annotation(_ann()) is True
    assert store.annotations_for("img_1") == [_ann()]
    qi = QualityIssue(id="qi_1", asset_id="img_1", check_version="v1", issue_type="decode_error",
                      severity=Severity.CRITICAL, disposition=Disposition.QUARANTINED)
    store.put_quality_issue(qi)
    assert store.quality_issues() == [qi] and store.quality_issues("other") == []
    dv = DatasetVersion(id="ds_1", manifest_uri="manifests/ds_1.json", manifest_sha256="2" * 64,
                        license_summary=("CC-BY-NC-SA-4.0",))
    store.put_dataset_version(dv)
    assert store.get_dataset_version("ds_1") == dv
    assert [a.id for a in store.all_assets()] == ["img_1"]


def test_transaction_rolls_back_on_error(store):
    with pytest.raises(RuntimeError):
        with store.transaction():
            store.put_source(SRC)
            raise RuntimeError("boom")
    assert store.get_source("mvtec_ad") is None
    with store.transaction():
        store.put_source(SRC)
        store.put_asset(_asset("img_1"))
    assert store.get_asset("img_1") is not None
```

- [ ] **Step 2: Başarısız olduğunu gör** — Run: `uv run pytest tests/unit/test_atomic.py tests/unit/test_domain_vision.py tests/unit/test_domain_data.py tests/unit/test_metadata_store.py -q` · Expected: ImportError / AttributeError.

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/storage/atomic.py`:
```python
"""Atomik ve idempotent dosya yazımı (needs §6.1 'Yayın', §6.2 idempotency)."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.hashing import sha256_bytes, sha256_file


def json_bytes(payload: Any) -> bytes:
    text = json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
    return (text + "\n").encode("utf-8")


def write_bytes_atomic(path: Path, data: bytes) -> str:
    """Aynı içerik no-op; farklı içerik çakışmadır; kısmi dosya asla görünmez."""
    digest = sha256_bytes(data)
    if path.exists():
        existing = sha256_file(path)
        if existing == digest:
            return digest
        raise IdempotencyConflict(
            f"{path.name} farklı içerikle zaten yayımlanmış",
            {"path": str(path), "existing_sha256": existing, "new_sha256": digest},
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return digest
```

`src/adapt_vision/storage/manifest.py` içinde `manifest_bytes` ve `write_manifest_atomic` şu hâle gelir (`os`, `tempfile`, `IdempotencyConflict` import'ları kaldırılır):
```python
def manifest_bytes(manifest: Manifest) -> bytes:
    return json_bytes(manifest.model_dump(mode="json"))


def write_manifest_atomic(manifest: Manifest, path: Path) -> str:
    """Manifesti atomik yazar; aynı içerik no-op, farklı içerik çakışmadır."""
    return write_bytes_atomic(path, manifest_bytes(manifest))
```

`src/adapt_vision/domain/data.py`: `Annotation` içine `label_source` satırından sonra `source_label: str | None = None  # kaynaktaki ham kusur tipi (ör. MVTec klasör adı)` eklenir; dosya sonuna:
```python
class ResearchSplitView(DomainModel):
    """Final test üyeliği çıkarılmış split ve tam split'e hash taahhüdü (needs §19.2)."""

    split: SplitVersion
    full_split_sha256: Sha256

    @model_validator(mode="after")
    def _no_final_members(self) -> ResearchSplitView:
        if self.split.assets_in(Split.FINAL_TEST):
            raise ValueError("araştırma görünümü final_test üyesi içeremez")
        return self
```

`src/adapt_vision/domain/vision.py`:
```python
"""Görsel model sürümü ve tahmin sözleşmeleri (needs §16.1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import model_validator

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.enums import TopLabel

ModelFamily = Literal["patchcore", "efficientad"]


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
            raise ValueError("threshold ve threshold_source birlikte verilmeli (eşik testte aranmaz)")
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
```

`src/adapt_vision/storage/metadata.py` — `_SCHEMA` sonuna eklenir:
```sql
CREATE TABLE IF NOT EXISTS annotations (
    id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES assets(id),
    body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_annotations_asset ON annotations(asset_id);
CREATE TABLE IF NOT EXISTS quality_issues (
    id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_quality_asset ON quality_issues(asset_id);
CREATE TABLE IF NOT EXISTS transform_runs (id TEXT PRIMARY KEY, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dataset_versions (id TEXT PRIMARY KEY, body TEXT NOT NULL);
```
(`quality_issues.asset_id` için yabancı anahtar yoktur: çözülemeyen dosyalar Asset olarak kaydedilmeden karantinaya alınır.) Sınıfa eklenenler:
```python
    # __init__ sonuna:
        self._tx_depth = 0

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """İç içe çağrılabilir; en dıştaki blok commit/rollback yapar."""
        self._tx_depth += 1
        try:
            yield
        except BaseException:
            if self._tx_depth == 1:
                self._conn.rollback()
            raise
        else:
            if self._tx_depth == 1:
                self._conn.commit()
        finally:
            self._tx_depth -= 1

    def put_annotation(self, annotation: Annotation) -> bool:
        return self._put("annotations", annotation.id, annotation, {"asset_id": annotation.asset_id})

    def annotations_for(self, asset_id: str) -> list[Annotation]:
        return self._list("annotations", Annotation, "asset_id = ?", (asset_id,))

    def put_quality_issue(self, issue: QualityIssue) -> bool:
        return self._put("quality_issues", issue.id, issue, {"asset_id": issue.asset_id})

    def quality_issues(self, asset_id: str | None = None) -> list[QualityIssue]:
        if asset_id is None:
            return self._list("quality_issues", QualityIssue)
        return self._list("quality_issues", QualityIssue, "asset_id = ?", (asset_id,))

    def put_transform_run(self, run: TransformRun) -> bool:
        return self._put("transform_runs", run.id, run, {})

    def get_transform_run(self, run_id: str) -> TransformRun | None:
        return self._get("transform_runs", run_id, TransformRun)

    def put_dataset_version(self, version: DatasetVersion) -> bool:
        return self._put("dataset_versions", version.id, version, {})

    def get_dataset_version(self, version_id: str) -> DatasetVersion | None:
        return self._get("dataset_versions", version_id, DatasetVersion)

    def all_assets(self) -> list[Asset]:
        return self._list("assets", Asset)

    def _list[M: DomainModel](
        self, table: str, model_type: type[M], where: str = "", params: tuple[str, ...] = ()
    ) -> list[M]:
        clause = f" WHERE {where}" if where else ""
        rows = self._conn.execute(
            f"SELECT body FROM {table}{clause} ORDER BY id", params
        ).fetchall()
        return [model_type.model_validate_json(row[0]) for row in rows]
```
`_put` içindeki `with self._conn:` bloğu şununla değişir (toplu yazımda satır başına fsync olmaması için):
```python
        try:
            self._conn.execute(
                f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
                [row_id, *extra.values(), body],
            )
        except sqlite3.Error:
            if self._tx_depth == 0:
                self._conn.rollback()
            raise
        if self._tx_depth == 0:
            self._conn.commit()
        return True
```
Gerekli import'lar: `from collections.abc import Iterator`, `from contextlib import contextmanager`, domain'den `Annotation, DatasetVersion, QualityIssue, TransformRun`.

`src/adapt_vision/contracts.py` — `EXPORTED_MODELS`'a `"research_split_view": ResearchSplitView`, `"model_version": ModelVersion`, `"prediction": Prediction` eklenir.

- [ ] **Step 4: Şemaları üret, testleri çalıştır** — `uv run python scripts/export_schemas.py`, `uv run pytest -q`, `uv run ruff check .` · Expected: tümü PASS.
- [ ] **Step 5: Commit** — `feat(storage): atomik yazım, depo tabloları, ResearchSplitView ve model sözleşmeleri`

---

### Task 2: MVTec AD alımı (PB-10, FR-01)

**Files:**
- Create: `src/adapt_vision/data/ingest_mvtec.py`
- Modify: `tests/fixtures/synthetic.py` (düzgün/ayırt edilebilir görüntüler, ikili maskeler, `license.txt`), `tests/conftest.py` (`mvtec_settings` fixture'ı)
- Test: `tests/unit/test_ingest_mvtec.py`

**Interfaces:**
- Consumes: `Settings`, `MetadataStore`, `EventLog`, `make_event`, `content_id`, `sha256_file`, `build_manifest`, `write_manifest_atomic`, `suggest_ontology`.
- Produces: sabitler `SOURCE_ID="mvtec_ad"`, `LICENSE_ID="CC-BY-NC-SA-4.0"`, `INDEX_COLUMNS`; `read_license_id(mvtec_root: Path) -> str`; `IngestResult(source, index: pd.DataFrame, raw_manifest_id, raw_manifest_path, raw_manifest_sha256, n_new_assets)`; `ingest_mvtec(settings, store, events, categories, *, archive_sha256, acquired_at, trace_id, mvtec_dirname="mvtec_ad") -> IngestResult`. İndeks sütunları: `asset_id, category, source_split, source_label, top_label, raw_uri, sha256, width, height, mime, registered, mask_asset_id, mask_uri, mask_sha256`. Test yardımcıları: `smooth_rgb(seed, size) -> np.ndarray`, `write_rgb(path, size, seed)`, `write_mask(path, size, box)`, `make_mvtec_tree(root)`.

- [ ] **Step 1: Fixture'ı güncelle** — `tests/fixtures/synthetic.py` tamamen şu hâle gelir:
```python
"""Lisans sorunu olmayan küçük sentetik görüntü fixture'ları."""

from pathlib import Path

import numpy as np
from PIL import Image

LICENSE_TEXT = "Attribution-NonCommercial-ShareAlike 4.0 International\n\n(sentetik fixture)\n"


def write_png(path: Path, size: tuple[int, int] = (16, 16), value: int = 128) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.full((size[1], size[0]), value, dtype=np.uint8)).save(path)
    return path


def smooth_rgb(seed: int, size: tuple[int, int] = (32, 32)) -> np.ndarray:
    """Düşük frekanslı rastgele desen: dHash ile birbirinden ayırt edilebilir."""
    rng = np.random.default_rng(seed)
    coarse = Image.fromarray(rng.integers(0, 256, (4, 4, 3), dtype=np.uint8))
    return np.asarray(coarse.resize(size, Image.Resampling.BILINEAR))


def write_rgb(path: Path, size: tuple[int, int] = (32, 32), seed: int = 0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(smooth_rgb(seed, size)).save(path)
    return path


def write_mask(
    path: Path, size: tuple[int, int] = (32, 32), box: tuple[int, int, int, int] = (4, 4, 12, 12)
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.zeros((size[1], size[0]), dtype=np.uint8)
    x0, y0, x1, y1 = box
    arr[y0:y1, x0:x1] = 255
    Image.fromarray(arr, mode="L").save(path)
    return path


def make_mvtec_tree(root: Path) -> Path:
    """MVTec AD dizin düzenini taklit eden minik ağaç (görüntüler birbirinden farklı)."""
    seed = iter(range(1000))
    for i in range(3):
        write_rgb(root / "bottle" / "train" / "good" / f"{i:03d}.png", (20, 10), next(seed))
    for i in range(2):
        write_rgb(root / "bottle" / "test" / "good" / f"{i:03d}.png", (20, 10), next(seed))
        write_rgb(root / "bottle" / "test" / "broken_large" / f"{i:03d}.png", (20, 10), next(seed))
        write_mask(root / "bottle" / "ground_truth" / "broken_large" / f"{i:03d}_mask.png", (20, 10))
    write_rgb(root / "bottle" / "test" / "crack" / "000.png", (20, 10), next(seed))  # maskesiz
    for i in range(2):
        write_rgb(root / "metal_nut" / "train" / "good" / f"{i:03d}.png", (16, 16), next(seed))
        write_rgb(root / "metal_nut" / "test" / "bent" / f"{i:03d}.png", (16, 16), next(seed))
    write_mask(root / "metal_nut" / "ground_truth" / "bent" / "000_mask.png", (16, 16))
    (root / "license").mkdir()
    (root / "license" / "LICENSE.txt").write_text("license text", encoding="utf-8")
    (root / "readme.txt").write_text("not a category", encoding="utf-8")
    (root / "license.txt").write_text(LICENSE_TEXT, encoding="utf-8")
    return root
```
`tests/conftest.py` sonuna:
```python
from adapt_vision.config import Settings


@pytest.fixture
def mvtec_settings(tmp_path):
    settings = Settings(data_root=tmp_path / "data", final_root=tmp_path / "final")
    make_mvtec_tree(settings.raw_dir / "mvtec_ad")
    return settings
```
Run: `uv run pytest tests/unit/test_mvtec_scan.py -q` · Expected: PASS (sayımlar değişmedi).

- [ ] **Step 2: Başarısız testi yaz** — `tests/unit/test_ingest_mvtec.py`:
```python
from datetime import UTC, datetime

import pytest

from adapt_vision.data.ingest_mvtec import LICENSE_ID, ingest_mvtec, read_license_id
from adapt_vision.domain.enums import DefectLabel, TopLabel
from adapt_vision.storage.events import EventLog
from adapt_vision.storage.metadata import MetadataStore

AT = datetime(2026, 11, 10, 12, 38, tzinfo=UTC)
ARCHIVE = "c" * 64


def _ingest(settings, store, categories=("bottle", "metal_nut")):
    return ingest_mvtec(settings, store, EventLog(settings.events_path), list(categories),
                        archive_sha256=ARCHIVE, acquired_at=AT, trace_id="trace_test")


def test_ingest_registers_images_masks_and_annotations(mvtec_settings):
    with MetadataStore(mvtec_settings.metadata_db) as store:
        result = _ingest(mvtec_settings, store)
        idx = result.index
        assert len(idx) == 12 and idx["registered"].all()
        assert idx["mask_asset_id"].notna().sum() == 3
        assert result.n_new_assets == 15  # 12 görüntü + 3 maske
        crack = idx[(idx.category == "bottle") & (idx.source_label == "crack")].iloc[0]
        ann = store.annotations_for(crack.asset_id)[0]
        assert ann.top_label is TopLabel.ANOMALY and ann.defect_label is DefectLabel.CRACK
        assert ann.mask_available is False and ann.source_label == "crack"
        good = idx[idx.source_label == "good"].iloc[0]
        good_ann = store.annotations_for(good.asset_id)[0]
        assert good_ann.top_label is TopLabel.NORMAL and good_ann.defect_label is None
        assert store.get_source("mvtec_ad").license_id == LICENSE_ID
        assert result.raw_manifest_path.is_file()


def test_ingest_is_idempotent(mvtec_settings):
    with MetadataStore(mvtec_settings.metadata_db) as store:
        first = _ingest(mvtec_settings, store)
        second = _ingest(mvtec_settings, store)
    assert second.n_new_assets == 0
    assert second.raw_manifest_sha256 == first.raw_manifest_sha256
    assert list(second.index["asset_id"]) == list(first.index["asset_id"])
    events = EventLog(mvtec_settings.events_path).read_all()
    assert [e.event_type for e in events] == ["data.ingested", "data.ingested"]


def test_undecodable_file_is_indexed_but_not_registered(mvtec_settings):
    bad = mvtec_settings.raw_dir / "mvtec_ad" / "bottle" / "test" / "good" / "000.png"
    bad.write_bytes(b"not an image")
    with MetadataStore(mvtec_settings.metadata_db) as store:
        idx = _ingest(mvtec_settings, store).index
        row = idx[idx.raw_uri == "mvtec_ad/bottle/test/good/000.png"].iloc[0]
        assert not row.registered and store.get_asset(row.asset_id) is None


def test_license_must_be_present_and_expected(mvtec_settings):
    root = mvtec_settings.raw_dir / "mvtec_ad"
    assert read_license_id(root) == LICENSE_ID
    (root / "license.txt").write_text("MIT License\n", encoding="utf-8")
    with pytest.raises(ValueError, match="lisans"):
        read_license_id(root)
    (root / "license.txt").unlink()
    with pytest.raises(FileNotFoundError):
        read_license_id(root)


def test_unknown_category_is_rejected(mvtec_settings):
    with MetadataStore(mvtec_settings.metadata_db) as store, pytest.raises(FileNotFoundError):
        _ingest(mvtec_settings, store, categories=("does_not_exist",))
```

- [ ] **Step 3: Başarısız olduğunu gör** — Expected: `ModuleNotFoundError: adapt_vision.data.ingest_mvtec`.

- [ ] **Step 4: Implementasyon** — `src/adapt_vision/data/ingest_mvtec.py`:
```python
"""MVTec AD alımı (FR-01, needs §6.1 'Alım').

Ham dosyalar yerinde okunur; kopyalanmaz, taşınmaz, değiştirilmez. Kaynağın parça veya
çekim oturumu kimliği olmadığından her görüntü tekil bir kaynak grubuna (`src_<asset_id>`)
atanır; gerçek gruplama tekrar tespitinde (data/dedup.py) yapılır.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import get_args

import pandas as pd
from PIL import Image

from adapt_vision.config import Settings
from adapt_vision.data.mvtec_scan import suggest_ontology
from adapt_vision.domain.data import Annotation, Asset, ImageMime, Source
from adapt_vision.domain.enums import AnnotationStatus, AssetType, TopLabel
from adapt_vision.storage.events import EventLog, make_event
from adapt_vision.storage.hashing import content_id, sha256_file
from adapt_vision.storage.manifest import build_manifest, write_manifest_atomic
from adapt_vision.storage.metadata import MetadataStore

SOURCE_ID = "mvtec_ad"
SOURCE_URI = "https://www.mvtec.com/company/research/datasets/mvtec-ad"
LICENSE_FIRST_LINE = "Attribution-NonCommercial-ShareAlike 4.0 International"
LICENSE_ID = "CC-BY-NC-SA-4.0"
GUIDELINE_VERSION = "mvtec_ad_official"
ALLOWED_MIME = frozenset(get_args(ImageMime))
INDEX_COLUMNS = [
    "asset_id", "category", "source_split", "source_label", "top_label", "raw_uri", "sha256",
    "width", "height", "mime", "registered", "mask_asset_id", "mask_uri", "mask_sha256",
]


@dataclass(frozen=True)
class IngestResult:
    source: Source
    index: pd.DataFrame
    raw_manifest_id: str
    raw_manifest_path: Path
    raw_manifest_sha256: str
    n_new_assets: int


def read_license_id(mvtec_root: Path) -> str:
    """Kaynağı/lisansı bilinmeyen veri alınmaz (needs §6.1)."""
    license_file = mvtec_root / "license.txt"
    if not license_file.is_file():
        raise FileNotFoundError(f"{license_file} yok; lisansı bilinmeyen veri alınmaz")
    lines = license_file.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    first = lines[0].strip() if lines else ""
    if first != LICENSE_FIRST_LINE:
        raise ValueError(f"beklenmeyen lisans metni: {first!r}")
    return LICENSE_ID


def _image_info(path: Path) -> tuple[int, int, str] | None:
    try:
        with Image.open(path) as img:
            mime = Image.MIME.get(img.format or "")
            if mime not in ALLOWED_MIME:
                return None
            return img.width, img.height, mime
    except (OSError, SyntaxError, ValueError):
        return None


def _iter_images(cat_dir: Path) -> Iterator[tuple[str, str, Path]]:
    for source_split in ("train", "test"):
        split_dir = cat_dir / source_split
        if not split_dir.is_dir():
            continue
        for label_dir in sorted(p for p in split_dir.iterdir() if p.is_dir()):
            for img in sorted(p for p in label_dir.iterdir() if p.suffix.lower() == ".png"):
                yield source_split, label_dir.name, img


def ingest_mvtec(
    settings: Settings,
    store: MetadataStore,
    events: EventLog,
    categories: Sequence[str],
    *,
    archive_sha256: str,
    acquired_at: datetime,
    trace_id: str,
    mvtec_dirname: str = "mvtec_ad",
) -> IngestResult:
    raw_dir = settings.raw_dir
    mvtec_root = raw_dir / mvtec_dirname
    license_id = read_license_id(mvtec_root)
    categories = sorted(categories)
    for category in categories:
        if not (mvtec_root / category / "train").is_dir():
            raise FileNotFoundError(f"kategori bulunamadı: {mvtec_root / category}")

    source = Source(
        id=SOURCE_ID, uri=SOURCE_URI, acquisition_time=acquired_at, license_id=license_id,
        access_scope="public", source_version=f"archive_sha256:{archive_sha256}",
    )
    rows: list[dict[str, object]] = []
    manifest_paths: list[str] = []
    n_new = 0
    with store.transaction():
        store.put_source(source)
        for category in categories:
            cat_dir = mvtec_root / category
            for source_split, label, img in _iter_images(cat_dir):
                rel = img.relative_to(raw_dir).as_posix()
                asset_id = content_id("img", SOURCE_ID, rel)
                group_id = f"src_{asset_id}"
                sha = sha256_file(img)
                manifest_paths.append(rel)
                mask_path = cat_dir / "ground_truth" / label / f"{img.stem}_mask.png"
                has_mask = label != "good" and mask_path.is_file()
                mask_rel = mask_path.relative_to(raw_dir).as_posix() if has_mask else None
                mask_sha = sha256_file(mask_path) if has_mask else None
                mask_id = content_id("mask", SOURCE_ID, mask_rel) if mask_rel else None
                if mask_rel:
                    manifest_paths.append(mask_rel)
                info = _image_info(img)
                top_label = TopLabel.NORMAL if label == "good" else TopLabel.ANOMALY
                rows.append({
                    "asset_id": asset_id, "category": category, "source_split": source_split,
                    "source_label": label, "top_label": top_label.value, "raw_uri": rel,
                    "sha256": sha, "width": info[0] if info else None,
                    "height": info[1] if info else None, "mime": info[2] if info else None,
                    "registered": info is not None, "mask_asset_id": mask_id,
                    "mask_uri": mask_rel, "mask_sha256": mask_sha,
                })
                if info is None:
                    continue  # doğrulama 'decode_error' ile karantinaya alır
                width, height, mime = info
                n_new += store.put_asset(Asset(
                    id=asset_id, source_id=SOURCE_ID, raw_uri=rel, sha256=sha, mime=mime,
                    width=width, height=height, group_id=group_id, asset_type=AssetType.IMAGE,
                ))
                mask_info = _image_info(mask_path) if mask_rel else None
                if mask_rel and mask_info:
                    n_new += store.put_asset(Asset(
                        id=mask_id, source_id=SOURCE_ID, raw_uri=mask_rel, sha256=mask_sha,
                        mime=mask_info[2], width=mask_info[0], height=mask_info[1],
                        group_id=group_id, asset_type=AssetType.MASK,
                    ))
                store.put_annotation(Annotation(
                    id=content_id("ann", asset_id, GUIDELINE_VERSION), asset_id=asset_id,
                    top_label=top_label,
                    defect_label=None if label == "good" else suggest_ontology(label),
                    mask_available=has_mask, mask_uri=mask_rel, mask_sha256=mask_sha,
                    annotator="mvtec", guideline_version=GUIDELINE_VERSION,
                    status=AnnotationStatus.VERIFIED, label_source="dataset_official",
                    source_label=label, created_at=acquired_at,
                ))

    manifest_id = f"raw_{SOURCE_ID}_" + "-".join(categories)
    manifest = build_manifest(
        manifest_id, raw_dir, manifest_paths,
        {"source_id": SOURCE_ID, "categories": categories, "license_id": license_id},
        now=acquired_at,
    )
    manifest_path = settings.manifests_dir / f"{manifest_id}.json"
    manifest_sha = write_manifest_atomic(manifest, manifest_path)
    index = pd.DataFrame(rows, columns=INDEX_COLUMNS)
    events.append(make_event(
        "data.ingested", trace_id, manifest_id,
        payload_ref=manifest_path.relative_to(settings.data_root).as_posix(),
        attributes={"n_images": len(index), "n_masks": int(index["mask_uri"].notna().sum()),
                    "n_new_assets": n_new, "n_unregistered": int((~index["registered"]).sum())},
    ))
    return IngestResult(source, index, manifest_id, manifest_path, manifest_sha, n_new)
```

- [ ] **Step 5: Testler ve lint** — `uv run pytest -q && uv run ruff check .` · Expected: PASS.
- [ ] **Step 6: Commit** — `feat(data): idempotent MVTec AD alımı ve ham manifest (PB-10)`

---

### Task 3: Bütünlük doğrulaması ve karantina (PB-11, FR-02, AC-02)

**Files:**
- Create: `src/adapt_vision/data/validate.py`
- Test: `tests/unit/test_validate.py`

**Interfaces:**
- Consumes: Task 2 indeks sütunları; `QualityIssue`, `Severity`, `Disposition`, `content_id`, `sha256_file`.
- Produces: `CHECK_VERSION="integrity_v1"`; `laplacian_variance(gray: np.ndarray) -> float`; `ValidationResult(issues: tuple[QualityIssue, ...], measurements: pd.DataFrame)` + `.quarantined -> frozenset[str]`, `.flagged -> frozenset[str]`; `validate_index(raw_dir: Path, index: pd.DataFrame) -> ValidationResult`. Ölçüm sütunları: `asset_id, blur_laplacian_var, brightness_mean, clipped_fraction`. Kritik tipler: `file_missing, hash_mismatch, decode_error, not_registered, unsupported_mode, mask_file_missing, mask_hash_mismatch, mask_decode_error, mask_dimension_mismatch, mask_not_binary`; uyarı tipleri: `mask_missing, mask_empty`.

- [ ] **Step 1: Başarısız testi yaz** — `tests/unit/test_validate.py`:
```python
from datetime import UTC, datetime

import numpy as np
from PIL import Image

from adapt_vision.data.ingest_mvtec import ingest_mvtec
from adapt_vision.data.validate import laplacian_variance, validate_index
from adapt_vision.domain.enums import Disposition, Severity
from adapt_vision.storage.events import EventLog
from adapt_vision.storage.metadata import MetadataStore
from tests.fixtures.synthetic import write_mask

AT = datetime(2026, 11, 10, tzinfo=UTC)


def _index(settings):
    with MetadataStore(settings.metadata_db) as store:
        return ingest_mvtec(settings, store, EventLog(settings.events_path), ["bottle", "metal_nut"],
                            archive_sha256="c" * 64, acquired_at=AT, trace_id="t").index


def _types(result, asset_id):
    return {i.issue_type for i in result.issues if i.asset_id == asset_id}


def test_clean_fixture_is_not_blocked(mvtec_settings):
    """AC-02: temiz veri yanlışlıkla bloklanmaz; maskesiz anomali yalnız uyarıdır."""
    idx = _index(mvtec_settings)
    result = validate_index(mvtec_settings.raw_dir, idx)
    assert result.quarantined == frozenset()
    crack_id = idx[idx.source_label == "crack"].asset_id.iloc[0]
    (issue,) = [i for i in result.issues if i.asset_id == crack_id]
    assert issue.issue_type == "mask_missing" and issue.severity is Severity.WARNING
    assert issue.disposition is Disposition.FLAGGED
    assert len(result.measurements) == len(idx)


def test_injected_faults_are_quarantined(mvtec_settings):
    root = mvtec_settings.raw_dir / "mvtec_ad" / "bottle"
    (root / "test" / "good" / "000.png").write_bytes(b"not an image")
    write_mask(root / "ground_truth" / "broken_large" / "000_mask.png", size=(5, 5))
    gray = np.full((10, 20), 128, dtype=np.uint8)
    Image.fromarray(gray, mode="L").save(root / "ground_truth" / "broken_large" / "001_mask.png")
    idx = _index(mvtec_settings)
    (mvtec_settings.raw_dir / "mvtec_ad" / "bottle" / "train" / "good" / "000.png").write_bytes(
        (mvtec_settings.raw_dir / "mvtec_ad" / "bottle" / "train" / "good" / "001.png").read_bytes()
    )  # alımdan sonra değiştirilmiş dosya
    result = validate_index(mvtec_settings.raw_dir, idx)

    def asset(uri):
        return idx[idx.raw_uri == f"mvtec_ad/bottle/{uri}"].asset_id.iloc[0]

    assert "decode_error" in _types(result, asset("test/good/000.png"))
    assert "mask_dimension_mismatch" in _types(result, asset("test/broken_large/000.png"))
    assert "mask_not_binary" in _types(result, asset("test/broken_large/001.png"))
    assert "hash_mismatch" in _types(result, asset("train/good/000.png"))
    assert len(result.quarantined) == 4
    assert all(i.disposition is Disposition.QUARANTINED
               for i in result.issues if i.severity is Severity.CRITICAL)


def test_issue_ids_are_deterministic(mvtec_settings):
    idx = _index(mvtec_settings)
    a = validate_index(mvtec_settings.raw_dir, idx)
    b = validate_index(mvtec_settings.raw_dir, idx)
    assert [i.id for i in a.issues] == [i.id for i in b.issues]


def test_laplacian_variance_tracks_sharpness():
    flat = np.full((32, 32), 100, dtype=np.uint8)
    checker = (np.indices((32, 32)).sum(axis=0) % 2 * 255).astype(np.uint8)
    blurred = np.asarray(Image.fromarray(checker).resize((8, 8)).resize((32, 32)))
    assert laplacian_variance(flat) == 0.0
    assert laplacian_variance(checker) > laplacian_variance(blurred) > 0.0
```

- [ ] **Step 2: Başarısız olduğunu gör** — Expected: `ModuleNotFoundError: adapt_vision.data.validate`.

- [ ] **Step 3: Implementasyon** — `src/adapt_vision/data/validate.py`:
```python
"""Yapısal ve görsel doğrulama, karantina (FR-02, needs §6.1).

Kritik bütünlük hataları karantinaya alınır. Görsel kalite yalnız ölçülür; kalite alarmı
tek başına silme/karantina nedeni değildir (needs §6.1). Ham dosyalar değiştirilmez.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from adapt_vision.domain.data import QualityIssue
from adapt_vision.domain.enums import Disposition, Severity
from adapt_vision.storage.hashing import content_id, sha256_file

CHECK_VERSION = "integrity_v1"
ALLOWED_MODES = frozenset({"RGB", "L"})
MEASUREMENT_COLUMNS = ["asset_id", "blur_laplacian_var", "brightness_mean", "clipped_fraction"]
_DECODE_ERRORS = (OSError, SyntaxError, ValueError)


@dataclass(frozen=True)
class ValidationResult:
    issues: tuple[QualityIssue, ...]
    measurements: pd.DataFrame

    @property
    def quarantined(self) -> frozenset[str]:
        return frozenset(i.asset_id for i in self.issues if i.severity is Severity.CRITICAL)

    @property
    def flagged(self) -> frozenset[str]:
        return frozenset(i.asset_id for i in self.issues if i.severity is Severity.WARNING)


def laplacian_variance(gray: np.ndarray) -> float:
    g = gray.astype(np.float64)
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def _issue(asset_id: str, issue_type: str, severity: Severity) -> QualityIssue:
    return QualityIssue(
        id=content_id("qi", asset_id, CHECK_VERSION, issue_type),
        asset_id=asset_id,
        check_version=CHECK_VERSION,
        issue_type=issue_type,
        severity=severity,
        disposition=Disposition.QUARANTINED if severity is Severity.CRITICAL else Disposition.FLAGGED,
    )


def _decode(path: Path) -> Image.Image:
    with Image.open(path) as img:
        img.verify()
    img = Image.open(path)
    img.load()
    return img


def _check_mask(raw_dir: Path, row, image_size: tuple[int, int]) -> list[tuple[str, Severity]]:
    if not isinstance(row.mask_uri, str):
        return [("mask_missing", Severity.WARNING)]
    path = raw_dir / row.mask_uri
    if not path.is_file():
        return [("mask_file_missing", Severity.CRITICAL)]
    found: list[tuple[str, Severity]] = []
    if sha256_file(path) != row.mask_sha256:
        found.append(("mask_hash_mismatch", Severity.CRITICAL))
    try:
        mask = _decode(path)
    except _DECODE_ERRORS:
        return [*found, ("mask_decode_error", Severity.CRITICAL)]
    with mask:
        if mask.size != image_size:
            found.append(("mask_dimension_mismatch", Severity.CRITICAL))
        values = np.unique(np.asarray(mask.convert("L")))
    if not set(values.tolist()) <= {0, 255}:
        found.append(("mask_not_binary", Severity.CRITICAL))
    elif values.tolist() == [0]:
        found.append(("mask_empty", Severity.WARNING))
    return found


def validate_index(raw_dir: Path, index: pd.DataFrame) -> ValidationResult:
    issues: list[QualityIssue] = []
    measurements: list[dict[str, object]] = []
    for row in index.itertuples(index=False):
        path = raw_dir / row.raw_uri
        found: list[tuple[str, Severity]] = []
        if not path.is_file():
            issues.append(_issue(row.asset_id, "file_missing", Severity.CRITICAL))
            continue
        if sha256_file(path) != row.sha256:
            found.append(("hash_mismatch", Severity.CRITICAL))
        try:
            img = _decode(path)
        except _DECODE_ERRORS:
            found.append(("decode_error", Severity.CRITICAL))
            issues.extend(_issue(row.asset_id, t, s) for t, s in found)
            continue
        with img:
            if not row.registered:
                found.append(("not_registered", Severity.CRITICAL))
            if img.mode not in ALLOWED_MODES:
                found.append(("unsupported_mode", Severity.CRITICAL))
            size = img.size
            gray = np.asarray(img.convert("L"))
        measurements.append({
            "asset_id": row.asset_id,
            "blur_laplacian_var": laplacian_variance(gray),
            "brightness_mean": float(gray.mean() / 255.0),
            "clipped_fraction": float(((gray <= 2) | (gray >= 253)).mean()),
        })
        if row.top_label == "anomaly":
            found.extend(_check_mask(raw_dir, row, size))
        issues.extend(_issue(row.asset_id, t, s) for t, s in found)
    return ValidationResult(tuple(issues), pd.DataFrame(measurements, columns=MEASUREMENT_COLUMNS))
```

- [ ] **Step 4: Testler ve lint** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(data): bütünlük doğrulaması, görsel ölçümler ve karantina (PB-11)`

---

### Task 4: Tekrar tespiti ve gruplama (PB-12, FR-03)

**Files:**
- Create: `src/adapt_vision/data/dedup.py`
- Test: `tests/unit/test_dedup.py`

**Interfaces:**
- Consumes: Task 2 indeks sütunları (`asset_id, category, raw_uri, sha256, registered`).
- Produces: `DHASH_SIZE=16`; `dhash(path: Path, hash_size: int = 16) -> np.ndarray` (paketlenmiş `uint8`, uzunluk `hash_size**2 // 8`); `pairwise_hamming(codes: np.ndarray) -> np.ndarray` (`int32`, n×n); `DuplicateResult(groups: pd.DataFrame, pairs: pd.DataFrame)`; `find_duplicates(raw_dir, index, *, max_distance: int, exclude: Collection[str] = ()) -> DuplicateResult`. `groups` sütunları: `asset_id, category, dup_group_id, group_size, nn_distance`; `pairs`: `asset_a, asset_b, category, kind ('exact'|'near'), distance`.

- [ ] **Step 1: Başarısız testi yaz** — `tests/unit/test_dedup.py`:
```python
import shutil

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from adapt_vision.data.dedup import dhash, find_duplicates, pairwise_hamming
from adapt_vision.storage.hashing import sha256_file
from tests.fixtures.synthetic import smooth_rgb, write_rgb


@pytest.fixture
def dup_tree(tmp_path):
    raw = tmp_path / "raw"
    d = raw / "c1" / "train" / "good"
    for i in range(5):
        write_rgb(d / f"{i}.png", (64, 64), seed=100 + i)
    shutil.copy(d / "0.png", d / "exact.png")                       # birebir kopya
    shifted = np.clip(smooth_rgb(101, (64, 64)).astype(int) + 3, 0, 255).astype(np.uint8)
    Image.fromarray(shifted).save(d / "near.png")                    # 1.png'nin parlaklık kaydırması
    write_rgb(raw / "c2" / "train" / "good" / "0.png", (64, 64), seed=100)  # başka kategori
    rows = []
    for p in sorted(raw.rglob("*.png")):
        rel = p.relative_to(raw).as_posix()
        rows.append({"asset_id": rel.replace("/", "_").removesuffix(".png"),
                     "category": rel.split("/")[0], "raw_uri": rel,
                     "sha256": sha256_file(p), "registered": True})
    return raw, pd.DataFrame(rows)


def test_dhash_is_compact_and_shift_invariant(dup_tree):
    raw, _ = dup_tree
    code = dhash(raw / "c1/train/good/1.png")
    assert code.dtype == np.uint8 and code.shape == (32,)
    assert pairwise_hamming(np.stack([code, dhash(raw / "c1/train/good/near.png")]))[0, 1] == 0


def test_pairwise_hamming_matches_bit_count():
    codes = np.array([[0b0000_0000], [0b1111_0000], [0b1111_1111]], dtype=np.uint8)
    assert pairwise_hamming(codes).tolist() == [[0, 4, 8], [4, 0, 4], [8, 4, 0]]


def test_groups_exact_and_near_duplicates_within_category(dup_tree):
    raw, idx = dup_tree
    result = find_duplicates(raw, idx, max_distance=4)
    g = result.groups.set_index("asset_id")
    assert g.loc["c1_train_good_0", "dup_group_id"] == g.loc["c1_train_good_exact", "dup_group_id"]
    assert g.loc["c1_train_good_1", "dup_group_id"] == g.loc["c1_train_good_near", "dup_group_id"]
    assert g.loc["c1_train_good_2", "group_size"] == 1
    assert g.loc["c2_train_good_0", "dup_group_id"] != g.loc["c1_train_good_0", "dup_group_id"]
    kinds = dict(zip(zip(result.pairs.asset_a, result.pairs.asset_b), result.pairs.kind, strict=True))
    assert kinds[("c1_train_good_0", "c1_train_good_exact")] == "exact"
    assert kinds[("c1_train_good_1", "c1_train_good_near")] == "near"
    assert (result.groups.group_size > 1).sum() == 4


def test_excluded_assets_are_ignored_and_distance_is_validated(dup_tree):
    raw, idx = dup_tree
    result = find_duplicates(raw, idx, max_distance=4, exclude={"c1_train_good_exact"})
    assert "c1_train_good_exact" not in set(result.groups.asset_id)
    with pytest.raises(ValueError):
        find_duplicates(raw, idx, max_distance=-1)
```

- [ ] **Step 2: Başarısız olduğunu gör** — Expected: `ModuleNotFoundError: adapt_vision.data.dedup`.

- [ ] **Step 3: Implementasyon** — `src/adapt_vision/data/dedup.py`:
```python
"""Exact ve algısal tekrar tespiti, grup oluşturma (FR-03, needs §5.3, §6.1).

Yakın tekrar tespitinin yüzde 100 başarılı olduğu varsayılmaz (needs §21); en yakın komşu
mesafesi her görüntü için raporlanır ki eşik ve kalan kaçak riski incelenebilsin.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from adapt_vision.storage.hashing import content_id

DHASH_SIZE = 16
GROUP_COLUMNS = ["asset_id", "category", "dup_group_id", "group_size", "nn_distance"]
PAIR_COLUMNS = ["asset_a", "asset_b", "category", "kind", "distance"]


@dataclass(frozen=True)
class DuplicateResult:
    groups: pd.DataFrame
    pairs: pd.DataFrame


def dhash(path: Path, hash_size: int = DHASH_SIZE) -> np.ndarray:
    """Fark hash'i: komşu piksel karşılaştırması; düzgün parlaklık kaymasına duyarsız."""
    with Image.open(path) as img:
        small = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.int16)
    return np.packbits((arr[:, 1:] > arr[:, :-1]).ravel())


def pairwise_hamming(codes: np.ndarray) -> np.ndarray:
    xor = codes[:, None, :] ^ codes[None, :, :]
    return np.bitwise_count(xor).sum(axis=-1, dtype=np.int32)


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def find_duplicates(
    raw_dir: Path, index: pd.DataFrame, *, max_distance: int, exclude: Collection[str] = ()
) -> DuplicateResult:
    if max_distance < 0:
        raise ValueError("max_distance >= 0 olmalı")
    excluded = set(exclude)
    usable = index[index["registered"] & ~index["asset_id"].isin(excluded)]
    group_rows: list[dict[str, object]] = []
    pair_rows: list[dict[str, object]] = []
    for category, cat in usable.groupby("category", sort=True):
        cat = cat.sort_values("asset_id").reset_index(drop=True)
        ids = cat["asset_id"].tolist()
        shas = cat["sha256"].tolist()
        codes = np.stack([dhash(raw_dir / uri) for uri in cat["raw_uri"]])
        dist = pairwise_hamming(codes)
        uf = _UnionFind(len(ids))
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                if shas[i] == shas[j]:
                    kind = "exact"
                elif dist[i, j] <= max_distance:
                    kind = "near"
                else:
                    continue
                uf.union(i, j)
                pair_rows.append({"asset_a": ids[i], "asset_b": ids[j], "category": category,
                                  "kind": kind, "distance": int(dist[i, j])})
        members: dict[int, list[str]] = {}
        for i in range(len(ids)):
            members.setdefault(uf.find(i), []).append(ids[i])
        masked = dist.astype(float)
        np.fill_diagonal(masked, np.inf)
        for i, asset_id in enumerate(ids):
            group = sorted(members[uf.find(i)])
            nn = float(masked[i].min()) if len(ids) > 1 else float("nan")
            group_rows.append({"asset_id": asset_id, "category": category,
                               "dup_group_id": content_id("grp", *group),
                               "group_size": len(group), "nn_distance": nn})
    return DuplicateResult(pd.DataFrame(group_rows, columns=GROUP_COLUMNS),
                           pd.DataFrame(pair_rows, columns=PAIR_COLUMNS))
```

- [ ] **Step 4: Testler ve lint** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(data): dHash tabanlı exact/near tekrar grupları (PB-12)`

---

### Task 5: Grup bazlı split, kilitleme ve araştırma görünümü (PB-13, FR-14)

**Files:**
- Create: `src/adapt_vision/data/split.py`, `src/adapt_vision/data/split_lock.py`
- Modify: `src/adapt_vision/data/split_guard.py` (bilinmeyen varlık → `SplitViolation`)
- Test: `tests/unit/test_split.py`, `tests/leakage/test_split_lock.py`, `tests/leakage/test_split_guard.py` (ekleme)

**Interfaces:**
- Consumes: indeks + `DuplicateResult.groups`; `SplitVersion`, `SplitAssignment`, `ResearchSplitView`; `write_bytes_atomic`, `json_bytes`, `sha256_json`, `sha256_bytes`.
- Produces: `SPLIT_RULES_VERSION="group_stratified_v1"`, `EVAL_SPLITS`, `DEFAULT_RATIOS`; `allocate_counts(n: int, ratios: Mapping[Split, float]) -> dict[Split, int]`; `SplitResult(split, excluded: pd.DataFrame, summary: pd.DataFrame)`; `build_split(index, groups, *, split_id, dataset_version_id, seed, rules, now, quarantined=frozenset(), ratios=DEFAULT_RATIOS) -> SplitResult`; `lock_split(split, settings) -> LockedSplit(view, full_sha256, view_sha256)`; `research_split_path(settings, split_id)`, `final_split_path(settings, split_id)`, `load_research_split(settings, split_id) -> ResearchSplitView`, `load_full_split(settings, split_id) -> SplitVersion` (taahhüt doğrulamalı).

- [ ] **Step 1: Başarısız testleri yaz**

`tests/unit/test_split.py`:
```python
from datetime import UTC, datetime

import pandas as pd
import pytest

from adapt_vision.data.split import allocate_counts, build_split
from adapt_vision.domain.enums import Split

NOW = datetime(2026, 11, 10, tzinfo=UTC)
R = {Split.DEV_SEARCH: 0.4, Split.DEV_CONFIRM: 0.2, Split.FINAL_TEST: 0.4}


@pytest.mark.parametrize("n,expected", [
    (10, (4, 2, 4)), (1, (1, 0, 0)), (3, (1, 1, 1)), (0, (0, 0, 0)), (7, (3, 1, 3)),
])
def test_allocate_counts_largest_remainder(n, expected):
    counts = allocate_counts(n, R)
    assert (counts[Split.DEV_SEARCH], counts[Split.DEV_CONFIRM], counts[Split.FINAL_TEST]) == expected
    assert sum(counts.values()) == n


def _fixture():
    rows, groups = [], []
    def add(aid, split, label, group=None):
        rows.append({"asset_id": aid, "category": "c1", "source_split": split,
                     "source_label": label, "top_label": "normal" if label == "good" else "anomaly",
                     "registered": True})
        groups.append({"asset_id": aid, "dup_group_id": group or f"grp_{aid}"})
    for i in range(6):
        add(f"tr{i}", "train", "good")
    for i in range(10):
        add(f"good{i}", "test", "good")
        add(f"crack{i}", "test", "crack")
    add("leak_train", "train", "good", group="grp_shared")
    add("leak_test", "test", "good", group="grp_shared")      # train ile tekrar grubu
    add("pair_a", "test", "scratch", group="grp_pair")
    add("pair_b", "test", "scratch", group="grp_pair")         # aynı grup → aynı bölme
    add("bad", "test", "crack")
    return pd.DataFrame(rows), pd.DataFrame(groups)


def _build(seed=42, **kw):
    idx, groups = _fixture()
    return build_split(idx, groups, split_id="split_t", dataset_version_id="ds_raw", seed=seed,
                       rules={"dedup_max_distance": 4}, now=NOW, quarantined=frozenset({"bad"}),
                       **kw)


def test_split_respects_groups_strata_and_exclusions():
    res = _build()
    sv = res.split
    assert set(sv.assets_in(Split.TRAIN)) == {f"tr{i}" for i in range(6)} | {"leak_train"}
    assert sv.split_of("pair_a") is sv.split_of("pair_b")
    assigned = {a.asset_id for a in sv.assignments}
    assert "bad" not in assigned and "leak_test" not in assigned
    assert set(res.excluded.reason) == {"quarantined", "cross_split_duplicate"}
    for label in ("good", "crack"):
        counts = res.summary[res.summary.source_label == label].set_index("split").n_images
        assert counts["dev_search"] == counts["final_test"] == 4 and counts["dev_confirm"] == 2


def test_split_is_deterministic_and_seed_sensitive():
    assert _build(seed=1).split == _build(seed=1).split
    assert _build(seed=1).split.assignments != _build(seed=2).split.assignments
    assert _build(seed=1).split.rules_hash != _build(seed=2).split.rules_hash


def test_train_must_be_normal_only():
    idx, groups = _fixture()
    idx.loc[idx.asset_id == "tr0", "top_label"] = "anomaly"
    with pytest.raises(ValueError, match="train"):
        build_split(idx, groups, split_id="s", dataset_version_id="d", seed=1, rules={}, now=NOW)
```

`tests/leakage/test_split_lock.py`:
```python
from datetime import UTC, datetime

import pytest

from adapt_vision.config import ConfigError, Settings
from adapt_vision.data.split_lock import (
    final_split_path, load_full_split, load_research_split, lock_split, research_split_path,
)
from adapt_vision.domain.data import SplitAssignment, SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import ArtifactMismatch

SV = SplitVersion(
    id="split_v1", dataset_version_id="ds_raw", seed=42, rules_hash="0" * 64,
    locked_at=datetime(2026, 11, 10, tzinfo=UTC),
    assignments=(
        SplitAssignment(asset_id="img_train", group_id="g1", split=Split.TRAIN),
        SplitAssignment(asset_id="img_dev", group_id="g2", split=Split.DEV_SEARCH),
        SplitAssignment(asset_id="img_final_secret", group_id="g3", split=Split.FINAL_TEST),
    ),
)


@pytest.fixture
def settings(tmp_path):
    return Settings(data_root=tmp_path / "data", final_root=tmp_path / "final")


def test_research_side_never_contains_final_ids(settings):
    """FR-14 / needs §19.2: veri kökündeki hiçbir dosya final kimliği içermez."""
    locked = lock_split(SV, settings)
    assert final_split_path(settings, "split_v1").is_file()
    for path in settings.data_root.rglob("*"):
        if path.is_file():
            assert b"img_final_secret" not in path.read_bytes(), path
    view = load_research_split(settings, "split_v1")
    assert view == locked.view and view.split.assets_in(Split.FINAL_TEST) == ()
    assert {a.asset_id for a in view.split.assignments} == {"img_train", "img_dev"}


def test_lock_is_idempotent_and_full_split_verifies_commitment(settings):
    first = lock_split(SV, settings)
    assert lock_split(SV, settings) == first
    assert load_full_split(settings, "split_v1") == SV
    path = final_split_path(settings, "split_v1")
    path.write_bytes(path.read_bytes().replace(b"img_dev", b"img_dex"))
    with pytest.raises(ArtifactMismatch):
        load_full_split(settings, "split_v1")


def test_lock_requires_final_root(tmp_path):
    with pytest.raises(ConfigError):
        lock_split(SV, Settings(data_root=tmp_path / "d"))
    assert not research_split_path(Settings(data_root=tmp_path / "d"), "split_v1").exists()
```

`tests/leakage/test_split_guard.py` sonuna:
```python
def test_unknown_asset_is_treated_as_violation(research):
    """Araştırma görünümünde final kimlikleri yoktur; bilinmeyen varlık da reddedilir."""
    with pytest.raises(SplitViolation):
        research.split_of("never_seen")
```

- [ ] **Step 2: Başarısız olduğunu gör** — Expected: ImportError'lar ve `KeyError` (guard).

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/data/split.py`:
```python
"""Grup bazlı, tabakalı, deterministik split (needs §5.3, DEC-002).

Önce gruplar, sonra bölme: aynı tekrar grubundaki görüntüler tek bölmededir. Resmi MVTec
`train/good` görüntüleri `train` bölmesine gider; resmi test görüntüleri (kategori, kaynak
etiketi) tabakaları içinde grup düzeyinde dev_search / dev_confirm / final_test'e ayrılır.
Resmi train ile tekrar grubu paylaşan test görüntüleri değerlendirme dışında bırakılır.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from adapt_vision.domain.data import SplitAssignment, SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.storage.hashing import sha256_bytes, sha256_json

SPLIT_RULES_VERSION = "group_stratified_v1"
EVAL_SPLITS = (Split.DEV_SEARCH, Split.DEV_CONFIRM, Split.FINAL_TEST)
DEFAULT_RATIOS: dict[Split, float] = {
    Split.DEV_SEARCH: 0.4, Split.DEV_CONFIRM: 0.2, Split.FINAL_TEST: 0.4,
}
SUMMARY_COLUMNS = ["category", "source_label", "split", "n_images"]


@dataclass(frozen=True)
class SplitResult:
    split: SplitVersion
    excluded: pd.DataFrame
    summary: pd.DataFrame


def allocate_counts(n: int, ratios: Mapping[Split, float]) -> dict[Split, int]:
    """En büyük kalan yöntemi; eşitlikte EVAL_SPLITS sırası."""
    if abs(sum(ratios[s] for s in EVAL_SPLITS) - 1.0) > 1e-9:
        raise ValueError("oranların toplamı 1 olmalı")
    targets = {s: ratios[s] * n for s in EVAL_SPLITS}
    counts = {s: int(np.floor(targets[s])) for s in EVAL_SPLITS}
    order = sorted(EVAL_SPLITS, key=lambda s: (-(targets[s] - counts[s]), EVAL_SPLITS.index(s)))
    for s in order[: n - sum(counts.values())]:
        counts[s] += 1
    return counts


def _stratum_rng(seed: int, key: str) -> np.random.Generator:
    salt = int(sha256_bytes(key.encode("utf-8"))[:8], 16)
    return np.random.default_rng(np.random.SeedSequence([seed, salt]))


def build_split(
    index: pd.DataFrame,
    groups: pd.DataFrame,
    *,
    split_id: str,
    dataset_version_id: str,
    seed: int,
    rules: Mapping[str, Any],
    now: datetime,
    quarantined: frozenset[str] = frozenset(),
    ratios: Mapping[Split, float] = DEFAULT_RATIOS,
) -> SplitResult:
    registered = index[index["registered"]]
    bad_train = registered[(registered.source_split == "train") & (registered.top_label != "normal")]
    if len(bad_train):
        raise ValueError(f"train yalnız normal içermeli; {len(bad_train)} ihlal")
    excluded = [{"asset_id": a, "reason": "quarantined"}
                for a in sorted(set(registered.asset_id) & quarantined)]
    usable = registered[~registered.asset_id.isin(quarantined)].merge(
        groups[["asset_id", "dup_group_id"]], on="asset_id", how="left", validate="one_to_one"
    )
    if usable.dup_group_id.isna().any():
        raise ValueError("her görüntünün bir tekrar grubu olmalı")

    assignments: list[SplitAssignment] = []
    strata: dict[str, list[tuple[str, list[str]]]] = {}
    for gid, g in usable.groupby("dup_group_id", sort=True):
        members = g.sort_values("asset_id")
        train_ids = members[members.source_split == "train"].asset_id.tolist()
        test_ids = members[members.source_split == "test"].asset_id.tolist()
        assignments += [SplitAssignment(asset_id=a, group_id=gid, split=Split.TRAIN)
                        for a in train_ids]
        if train_ids:
            excluded += [{"asset_id": a, "reason": "cross_split_duplicate"} for a in test_ids]
            continue
        key = f"{members.category.iloc[0]}::" + "|".join(sorted(set(members.source_label)))
        strata.setdefault(key, []).append((gid, test_ids))

    for key in sorted(strata):
        entries = sorted(strata[key])
        order = _stratum_rng(seed, key).permutation(len(entries))
        counts = allocate_counts(len(entries), ratios)
        cursor = 0
        for split in EVAL_SPLITS:
            for pos in order[cursor: cursor + counts[split]]:
                gid, ids = entries[pos]
                assignments += [SplitAssignment(asset_id=a, group_id=gid, split=split) for a in ids]
            cursor += counts[split]

    rules_hash = sha256_json({
        "version": SPLIT_RULES_VERSION, "seed": seed,
        "ratios": {s.value: ratios[s] for s in EVAL_SPLITS}, **dict(rules),
    })
    split = SplitVersion(
        id=split_id, dataset_version_id=dataset_version_id, seed=seed, rules_hash=rules_hash,
        assignments=tuple(sorted(assignments, key=lambda a: a.asset_id)), locked_at=now,
    )
    lookup = usable.set_index("asset_id")
    summary = (
        pd.DataFrame([{"category": lookup.at[a.asset_id, "category"],
                       "source_label": lookup.at[a.asset_id, "source_label"],
                       "split": a.split.value} for a in split.assignments])
        .groupby(["category", "source_label", "split"]).size().rename("n_images").reset_index()
    )
    return SplitResult(split, pd.DataFrame(excluded, columns=["asset_id", "reason"]),
                       summary[SUMMARY_COLUMNS])
```

`src/adapt_vision/data/split_lock.py`:
```python
"""Split kilidi: tam split final köküne, araştırma görünümü veri köküne (needs §5.3, §19.2)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from adapt_vision.config import ConfigError, Settings
from adapt_vision.domain.data import ResearchSplitView, SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import ArtifactMismatch
from adapt_vision.storage.atomic import json_bytes, write_bytes_atomic
from adapt_vision.storage.hashing import sha256_bytes


@dataclass(frozen=True)
class LockedSplit:
    view: ResearchSplitView
    full_sha256: str
    view_sha256: str


def _final_root(settings: Settings) -> Path:
    if settings.final_root is None:
        raise ConfigError("split kilidi için ADAPT_FINAL_ROOT gerekli (needs §19.2)")
    return settings.final_root


def final_split_path(settings: Settings, split_id: str) -> Path:
    return _final_root(settings) / "splits" / f"{split_id}.json"


def research_split_path(settings: Settings, split_id: str) -> Path:
    return settings.data_root / "splits" / f"{split_id}.research.json"


def lock_split(split: SplitVersion, settings: Settings) -> LockedSplit:
    full_path = final_split_path(settings, split.id)
    full_sha = write_bytes_atomic(full_path, json_bytes(split.model_dump(mode="json")))
    research = SplitVersion.model_validate({
        **split.model_dump(mode="json"),
        "assignments": [a.model_dump(mode="json") for a in split.assignments
                        if a.split is not Split.FINAL_TEST],
    })
    view = ResearchSplitView(split=research, full_split_sha256=full_sha)
    view_sha = write_bytes_atomic(
        research_split_path(settings, split.id), json_bytes(view.model_dump(mode="json"))
    )
    return LockedSplit(view, full_sha, view_sha)


def load_research_split(settings: Settings, split_id: str) -> ResearchSplitView:
    return ResearchSplitView.model_validate_json(research_split_path(settings, split_id).read_bytes())


def load_full_split(settings: Settings, split_id: str) -> SplitVersion:
    """Yalnız evaluator profili için; araştırma görünümündeki hash taahhüdünü doğrular."""
    data = final_split_path(settings, split_id).read_bytes()
    expected = load_research_split(settings, split_id).full_split_sha256
    actual = sha256_bytes(data)
    if actual != expected:
        raise ArtifactMismatch("tam split taahhüt edilen hash ile uyuşmuyor",
                               {"split_id": split_id, "expected": expected, "actual": actual})
    return SplitVersion.model_validate_json(data)
```

`src/adapt_vision/data/split_guard.py` — `split_of` şu hâle gelir:
```python
    def split_of(self, asset_id: str) -> Split:
        try:
            split = self._split_version.split_of(asset_id)
        except KeyError as exc:
            raise SplitViolation(
                "varlık bu split görünümünde yok (final_test olabilir)",
                {"asset_id": asset_id, "split_version": self._split_version.id},
            ) from exc
        self.check(split)
        return split
```

- [ ] **Step 4: Testler ve lint** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(data): grup bazlı tabakalı split, final köküne kilit ve araştırma görünümü (PB-13)`

---

### Task 6: Dönüşümler, koordinat geri eşleme, lineage ve veri sürümü yayımı (PB-14, FR-04, FR-06)

**Files:**
- Create: `src/adapt_vision/data/transforms.py`, `src/adapt_vision/data/publish.py`
- Test: `tests/unit/test_transforms.py`, `tests/unit/test_publish.py`

**Interfaces:**
- Produces: `ResizePadSpec(target: PositiveInt, fill: int = 0)`, `PadInfo(orig_width, orig_height, target, scale, new_width, new_height, pad_left, pad_top)`; `compute_pad_info(width, height, target) -> PadInfo`; `resize_pad(img, spec, *, is_mask) -> tuple[Image.Image, PadInfo]`; `map_to_original(arr: np.ndarray, info: PadInfo, *, nearest: bool) -> np.ndarray`; `point_to_original(x, y, info) -> tuple[float, float]`; `TRANSFORM_NAME="resize_pad_v1"`; `apply_resize_pad(src, dst, spec, *, parent_asset_id, output_asset_id, is_mask, now) -> TransformRun`; `lineage(asset_id, runs) -> list[str]`; `publish_dataset_version(settings, store, *, version_id, root, relative_paths, license_summary, now, parent_version=None, transform_ids=(), metadata=None) -> DatasetVersion`.

- [ ] **Step 1: Başarısız testleri yaz**

`tests/unit/test_transforms.py`:
```python
from datetime import UTC, datetime

import numpy as np
import pytest
from PIL import Image

from adapt_vision.data.transforms import (
    ResizePadSpec, apply_resize_pad, compute_pad_info, lineage, map_to_original,
    point_to_original, resize_pad,
)
from adapt_vision.domain.data import TransformRun

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_pad_info_preserves_aspect_ratio():
    info = compute_pad_info(200, 100, 64)
    assert (info.new_width, info.new_height) == (64, 32)
    assert (info.pad_left, info.pad_top) == (0, 16) and info.scale == pytest.approx(0.32)


def test_mask_roundtrip_keeps_defect_location():
    """needs §7.2: maske nearest-neighbor ile dönüşür; ısı haritası orijinal koordinata döner."""
    mask = np.zeros((100, 200), dtype=np.uint8)
    mask[40:60, 120:160] = 255
    out, info = resize_pad(Image.fromarray(mask, mode="L"), ResizePadSpec(target=128), is_mask=True)
    small = np.asarray(out)
    assert small.shape == (128, 128) and set(np.unique(small).tolist()) <= {0, 255}
    back = map_to_original(small.astype(np.float32), info, nearest=True) > 127
    truth = mask > 127
    iou = (back & truth).sum() / (back | truth).sum()
    assert back.shape == (100, 200) and iou > 0.85


def test_point_mapping_inverts_forward_transform():
    info = compute_pad_info(700, 700, 256)
    x, y = point_to_original(info.pad_left + 128.0, info.pad_top + 64.0, info)
    assert x == pytest.approx(128 / info.scale) and y == pytest.approx(64 / info.scale)


def test_apply_records_lineage(tmp_path):
    src = tmp_path / "a.png"
    Image.fromarray(np.full((10, 20, 3), 7, dtype=np.uint8)).save(src)
    run = apply_resize_pad(src, tmp_path / "out" / "a_r16.png", ResizePadSpec(target=16),
                           parent_asset_id="img_a", output_asset_id="img_a_r16", is_mask=False,
                           now=NOW)
    assert run.parent_asset_ids == ("img_a",) and run.output_asset_ids == ("img_a_r16",)
    assert run.parameters["name"] == "resize_pad_v1" and run.parameters["target"] == 16
    assert len(run.code_hash) == 64
    with Image.open(tmp_path / "out" / "a_r16.png") as img:
        assert img.size == (16, 16)
    second = TransformRun(id="tr_2", parent_asset_ids=("img_a_r16",), parameters={},
                          code_hash="x", output_asset_ids=("img_a_r16_n",), created_at=NOW)
    assert lineage("img_a_r16_n", [run, second]) == ["img_a_r16_n", "img_a_r16", "img_a"]
    loop = TransformRun(id="tr_3", parent_asset_ids=("img_a_r16_n",), parameters={},
                        code_hash="x", output_asset_ids=("img_a",), created_at=NOW)
    with pytest.raises(ValueError, match="döngü"):
        lineage("img_a_r16_n", [run, second, loop])
```

`tests/unit/test_publish.py`:
```python
from datetime import UTC, datetime

from adapt_vision.config import Settings
from adapt_vision.data.publish import publish_dataset_version
from adapt_vision.storage.manifest import read_manifest, verify_manifest_files
from adapt_vision.storage.metadata import MetadataStore

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_publish_writes_manifest_and_record(tmp_path):
    settings = Settings(data_root=tmp_path / "data")
    root = settings.raw_dir
    (root / "x").mkdir(parents=True)
    (root / "x" / "1.png").write_bytes(b"1")
    with MetadataStore(settings.metadata_db) as store:
        dv = publish_dataset_version(settings, store, version_id="ds_r1", root=root,
                                     relative_paths=["x/1.png"], license_summary=("L",), now=NOW,
                                     parent_version="ds_raw", metadata={"root": "raw"})
        assert store.get_dataset_version("ds_r1") == dv
        again = publish_dataset_version(settings, store, version_id="ds_r1", root=root,
                                        relative_paths=["x/1.png"], license_summary=("L",),
                                        now=NOW, parent_version="ds_raw", metadata={"root": "raw"})
    assert again == dv and dv.manifest_uri == "manifests/ds_r1.json"
    manifest = read_manifest(settings.data_root / dv.manifest_uri, expected_sha256=dv.manifest_sha256)
    assert verify_manifest_files(manifest, root) == [] and manifest.metadata["root"] == "raw"
```

- [ ] **Step 2: Başarısız olduğunu gör** — Expected: ImportError.

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/data/transforms.py`:
```python
"""Sürümlü dönüşümler ve lineage (FR-04, FR-06, needs §6.1 'Dönüşüm', §7.2).

Varsayılan: en-boy oranı korunarak resize + pad. Maskeler nearest-neighbor ile dönüşür;
ısı haritaları `map_to_original` ile orijinal koordinatlara geri eşlenir.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image
from pydantic import Field, NonNegativeInt, PositiveFloat, PositiveInt

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.data import TransformRun
from adapt_vision.storage.hashing import content_id, sha256_file, sha256_json

TRANSFORM_NAME = "resize_pad_v1"


class ResizePadSpec(DomainModel):
    target: PositiveInt
    fill: int = Field(default=0, ge=0, le=255)


class PadInfo(DomainModel):
    orig_width: PositiveInt
    orig_height: PositiveInt
    target: PositiveInt
    scale: PositiveFloat
    new_width: PositiveInt
    new_height: PositiveInt
    pad_left: NonNegativeInt
    pad_top: NonNegativeInt


def compute_pad_info(width: int, height: int, target: int) -> PadInfo:
    scale = target / max(width, height)
    new_w = max(1, min(target, round(width * scale)))
    new_h = max(1, min(target, round(height * scale)))
    return PadInfo(orig_width=width, orig_height=height, target=target, scale=scale,
                   new_width=new_w, new_height=new_h,
                   pad_left=(target - new_w) // 2, pad_top=(target - new_h) // 2)


def resize_pad(img: Image.Image, spec: ResizePadSpec, *, is_mask: bool) -> tuple[Image.Image, PadInfo]:
    info = compute_pad_info(img.width, img.height, spec.target)
    resample = Image.Resampling.NEAREST if is_mask else Image.Resampling.BILINEAR
    resized = img.resize((info.new_width, info.new_height), resample)
    fill = spec.fill if img.mode in ("L", "F") else (spec.fill,) * len(img.getbands())
    canvas = Image.new(img.mode, (spec.target, spec.target), fill)
    canvas.paste(resized, (info.pad_left, info.pad_top))
    return canvas, info


def map_to_original(arr: np.ndarray, info: PadInfo, *, nearest: bool) -> np.ndarray:
    crop = np.asarray(arr, dtype=np.float32)[
        info.pad_top: info.pad_top + info.new_height, info.pad_left: info.pad_left + info.new_width
    ]
    resample = Image.Resampling.NEAREST if nearest else Image.Resampling.BILINEAR
    back = Image.fromarray(crop, mode="F").resize((info.orig_width, info.orig_height), resample)
    return np.asarray(back)


def point_to_original(x: float, y: float, info: PadInfo) -> tuple[float, float]:
    return (x - info.pad_left) / info.scale, (y - info.pad_top) / info.scale


def apply_resize_pad(
    src: Path, dst: Path, spec: ResizePadSpec, *, parent_asset_id: str, output_asset_id: str,
    is_mask: bool, now: datetime,
) -> TransformRun:
    with Image.open(src) as img:
        out, info = resize_pad(img, spec, is_mask=is_mask)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, format="PNG")
    params = {"name": TRANSFORM_NAME, **spec.model_dump(mode="json", exclude={"schema_version"})}
    return TransformRun(
        id=content_id("tr", parent_asset_id, TRANSFORM_NAME, sha256_json(params)),
        parent_asset_ids=(parent_asset_id,),
        parameters={**params, "is_mask": is_mask,
                    "pad_info": info.model_dump(mode="json", exclude={"schema_version"})},
        code_hash=sha256_file(Path(__file__)),
        output_asset_ids=(output_asset_id,),
        created_at=now,
    )


def lineage(asset_id: str, runs: Iterable[TransformRun]) -> list[str]:
    """Türev varlıktan köke parent zinciri (needs §6.2 lineage)."""
    by_output = {out: run for run in runs for out in run.output_asset_ids}
    chain = [asset_id]
    while chain[-1] in by_output:
        parent = by_output[chain[-1]].parent_asset_ids[0]
        if parent in chain:
            raise ValueError(f"lineage döngüsü: {parent}")
        chain.append(parent)
    return chain
```

`src/adapt_vision/data/publish.py`:
```python
"""Değişmez DatasetVersion yayımı (FR-04, needs §6.1 'Yayın')."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from adapt_vision.config import Settings
from adapt_vision.domain.data import DatasetVersion
from adapt_vision.storage.manifest import build_manifest, write_manifest_atomic
from adapt_vision.storage.metadata import MetadataStore


def publish_dataset_version(
    settings: Settings,
    store: MetadataStore,
    *,
    version_id: str,
    root: Path,
    relative_paths: Iterable[str],
    license_summary: Sequence[str],
    now: datetime,
    parent_version: str | None = None,
    transform_ids: Sequence[str] = (),
    metadata: Mapping[str, Any] | None = None,
) -> DatasetVersion:
    manifest = build_manifest(version_id, root, relative_paths, metadata, now=now)
    path = settings.manifests_dir / f"{version_id}.json"
    sha = write_manifest_atomic(manifest, path)
    version = DatasetVersion(
        id=version_id, manifest_uri=path.relative_to(settings.data_root).as_posix(),
        manifest_sha256=sha, parent_version=parent_version, transform_ids=tuple(transform_ids),
        license_summary=tuple(license_summary),
    )
    store.put_dataset_version(version)
    return version
```

- [ ] **Step 4: Testler ve lint** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(data): resize+pad, koordinat geri eşleme, lineage ve DatasetVersion yayımı (PB-14)`

---

### Task 7: Uçtan uca hazırlık, araştırma paketi ve CLI (gerçek veriyle)

**Files:**
- Create: `src/adapt_vision/data/pipeline.py`, `src/adapt_vision/data/bundle.py`, `docs/decisions/DEC-002-split-and-dedup.md`
- Modify: `src/adapt_vision/interfaces/cli.py` (`dedup-stats`, `prepare`, `bundle` komutları)
- Test: `tests/integration/test_pipeline.py`

**Interfaces:**
- Consumes: Task 2–6.
- Produces: `PrepareConfig(categories, archive_sha256, acquired_at, seed, max_distance, split_id, ratios=DEFAULT_RATIOS)`; `PrepareSummary(raw_version, research_version, locked, n_images, n_quarantined, n_flagged, n_excluded, n_multi_groups, split_counts, report_dir)`; `prepare_mvtec(settings, config, *, trace_id, now) -> PrepareSummary`; `research_version_id(split_id) -> str` (`f"ds_research_{split_id}"`); `build_research_bundle(settings, split_id) -> Path`, `extract_bundle(zip_path, dest) -> BundleContents(root, view, index, manifest)` (manifest dosya doğrulaması yapar, uyuşmazlıkta `ArtifactMismatch`).

**Paket düzeni (zip, ZIP_STORED):** `bundle.json` (split_id, view sha, dataset version), `research_split.json`, `research_index.parquet` (yalnız train+dev satırları), `manifest.json` (araştırma DatasetVersion manifesti), `raw/<raw_uri>` dosyaları.

- [ ] **Step 1: Başarısız entegrasyon testi** — `tests/integration/test_pipeline.py`:
```python
from datetime import UTC, datetime

import pytest

from adapt_vision.data.bundle import build_research_bundle, extract_bundle
from adapt_vision.data.pipeline import PrepareConfig, prepare_mvtec
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import ArtifactMismatch

AT = datetime(2026, 11, 10, 12, 38, tzinfo=UTC)


def _config(**kw):
    base = dict(categories=("bottle", "metal_nut"), archive_sha256="c" * 64, acquired_at=AT,
                seed=42, max_distance=4, split_id="split_t1")
    base.update(kw)
    return PrepareConfig(**base)


def test_prepare_end_to_end_and_idempotent(mvtec_settings):
    s1 = prepare_mvtec(mvtec_settings, _config(), trace_id="t1", now=AT)
    s2 = prepare_mvtec(mvtec_settings, _config(), trace_id="t2", now=AT)
    assert s1.locked == s2.locked and s1.research_version == s2.research_version
    assert s1.n_images == 12 and s1.n_quarantined == 0
    assert s1.split_counts["train"] == 5
    assert (s1.report_dir / "summary.md").is_file()
    assert s1.research_version.parent_version == s1.raw_version.id


def test_bundle_excludes_final_test_and_verifies(mvtec_settings, tmp_path):
    summary = prepare_mvtec(mvtec_settings, _config(), trace_id="t", now=AT)
    zip_path = build_research_bundle(mvtec_settings, "split_t1")
    contents = extract_bundle(zip_path, tmp_path / "colab")
    research_ids = {a.asset_id for a in contents.view.split.assignments}
    assert set(contents.index.asset_id) == research_ids
    assert contents.view.split.assets_in(Split.FINAL_TEST) == ()
    final_ids = set(summary.locked.view.split.assets_in(Split.FINAL_TEST))
    assert final_ids.isdisjoint(research_ids)
    victim = contents.root / contents.manifest.entries[0].path
    victim.write_bytes(b"tampered")
    with pytest.raises(ArtifactMismatch):
        open_bundle(tmp_path / "colab")
```
(`open_bundle(dest)` açılmış bir paketi yeniden doğrular; `extract_bundle` açıp `open_bundle` çağırır. Import: `from adapt_vision.data.bundle import build_research_bundle, extract_bundle, open_bundle`.)

- [ ] **Step 2: Başarısız olduğunu gör.**

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/data/pipeline.py`:
```python
"""Uçtan uca veri hazırlığı: alım → doğrulama → tekrar → split → kilit → yayım (needs §6.1)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from adapt_vision.config import Settings
from adapt_vision.data.dedup import find_duplicates
from adapt_vision.data.ingest_mvtec import LICENSE_ID, ingest_mvtec
from adapt_vision.data.publish import publish_dataset_version
from adapt_vision.data.split import DEFAULT_RATIOS, build_split
from adapt_vision.data.split_lock import LockedSplit, lock_split
from adapt_vision.data.validate import validate_index
from adapt_vision.domain.data import DatasetVersion
from adapt_vision.domain.enums import Split
from adapt_vision.storage.events import EventLog, make_event
from adapt_vision.storage.metadata import MetadataStore


@dataclass(frozen=True)
class PrepareConfig:
    categories: tuple[str, ...]
    archive_sha256: str
    acquired_at: datetime
    seed: int
    max_distance: int
    split_id: str
    ratios: Mapping[Split, float] = field(default_factory=lambda: dict(DEFAULT_RATIOS))


@dataclass(frozen=True)
class PrepareSummary:
    raw_version: DatasetVersion
    research_version: DatasetVersion
    locked: LockedSplit
    n_images: int
    n_quarantined: int
    n_flagged: int
    n_excluded: int
    n_multi_groups: int
    split_counts: dict[str, int]
    report_dir: Path


def research_version_id(split_id: str) -> str:
    return f"ds_research_{split_id}"


def research_index_path(settings: Settings, split_id: str) -> Path:
    return settings.data_root / "indexes" / f"research_{split_id}.parquet"


def prepare_mvtec(
    settings: Settings, config: PrepareConfig, *, trace_id: str, now: datetime
) -> PrepareSummary:
    events = EventLog(settings.events_path)
    report_dir = settings.data_root / "reports" / config.split_id
    report_dir.mkdir(parents=True, exist_ok=True)
    with MetadataStore(settings.metadata_db) as store:
        ing = ingest_mvtec(settings, store, events, list(config.categories),
                           archive_sha256=config.archive_sha256, acquired_at=config.acquired_at,
                           trace_id=trace_id)
        raw_version = DatasetVersion(
            id=ing.raw_manifest_id,
            manifest_uri=ing.raw_manifest_path.relative_to(settings.data_root).as_posix(),
            manifest_sha256=ing.raw_manifest_sha256, license_summary=(LICENSE_ID,),
        )
        store.put_dataset_version(raw_version)

        val = validate_index(settings.raw_dir, ing.index)
        with store.transaction():
            for issue in val.issues:
                store.put_quality_issue(issue)
        events.append(make_event("data.validated", trace_id, ing.raw_manifest_id, attributes={
            "n_quarantined": len(val.quarantined), "n_flagged": len(val.flagged)}))

        dup = find_duplicates(settings.raw_dir, ing.index, max_distance=config.max_distance,
                              exclude=val.quarantined)
        events.append(make_event("data.deduplicated", trace_id, ing.raw_manifest_id, attributes={
            "max_distance": config.max_distance, "n_pairs": len(dup.pairs)}))

        res = build_split(ing.index, dup.groups, split_id=config.split_id,
                          dataset_version_id=raw_version.id, seed=config.seed,
                          rules={"dedup": "dhash16", "dedup_max_distance": config.max_distance},
                          now=now, quarantined=val.quarantined, ratios=config.ratios)
        locked = lock_split(res.split, settings)
        events.append(make_event("data.split_locked", trace_id, config.split_id,
                                 attributes={"view_sha256": locked.view_sha256}))

        research_ids = {a.asset_id for a in locked.view.split.assignments}
        research_rows = ing.index[ing.index.asset_id.isin(research_ids)]
        paths = research_rows.raw_uri.tolist() + research_rows.mask_uri.dropna().tolist()
        research_version = publish_dataset_version(
            settings, store, version_id=research_version_id(config.split_id),
            root=settings.raw_dir, relative_paths=paths, license_summary=(LICENSE_ID,), now=now,
            parent_version=raw_version.id,
            metadata={"root": "raw", "split_id": config.split_id,
                      "research_split_sha256": locked.view_sha256,
                      "categories": sorted(config.categories)},
        )
        events.append(make_event("data.dataset_published", trace_id, research_version.id))

    split_lookup = {a.asset_id: a.split.value for a in locked.view.split.assignments}
    research_index = research_rows.assign(split=research_rows.asset_id.map(split_lookup))
    path = research_index_path(settings, config.split_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    research_index.to_parquet(path, index=False)

    research_summary = res.summary[res.summary.split != Split.FINAL_TEST.value]
    val.measurements.to_parquet(report_dir / "quality_measurements.parquet", index=False)
    pd.DataFrame([i.model_dump(mode="json") for i in val.issues]).to_csv(
        report_dir / "quality_issues.csv", index=False)
    dup.groups.to_parquet(report_dir / "dedup_groups.parquet", index=False)
    dup.pairs.to_csv(report_dir / "dedup_pairs.csv", index=False)
    research_summary.to_csv(report_dir / "split_summary_research.csv", index=False)
    n_multi = int(dup.groups.drop_duplicates("dup_group_id").group_size.gt(1).sum())
    counts = {s.value: len(res.split.assets_in(s)) for s in Split}
    nn = dup.groups.groupby("category").nn_distance.describe(percentiles=[0.01, 0.05, 0.5])
    lines = [
        f"# Veri hazırlık raporu — {config.split_id}", "",
        f"- Ham sürüm: `{raw_version.id}` (`{raw_version.manifest_sha256}`)",
        f"- Araştırma sürümü: `{research_version.id}` (`{research_version.manifest_sha256}`)",
        f"- Araştırma split görünümü SHA-256: `{locked.view_sha256}`",
        f"- Görüntü: {len(ing.index)} · karantina: {len(val.quarantined)} · "
        f"uyarı: {len(val.flagged)} · dışlanan: {len(res.excluded)} · çoklu tekrar grubu: {n_multi}",
        f"- Bölme sayıları: {counts}", "",
        "## En yakın komşu dHash mesafesi (kategori bazında)", "", nn.to_markdown(), "",
        "## Araştırma bölmeleri (final_test hariç)", "", research_summary.to_markdown(index=False),
    ]
    (report_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return PrepareSummary(raw_version, research_version, locked, len(ing.index),
                          len(val.quarantined), len(val.flagged), len(res.excluded), n_multi,
                          counts, report_dir)
```
`pyproject.toml` bağımlılıklarına `"tabulate>=0.9"` eklenir (`DataFrame.to_markdown`).
Not: `summary.md` bölme sayıları final_test toplamını içerir ama kimlik içermez; kimlik sızıntısı testi (Task 5) kimlik dizgilerini denetler.

`src/adapt_vision/data/bundle.py`:
```python
"""Colab araştırma paketi: final test içermeyen, hash doğrulamalı zip (ADR-003, needs §19.2)."""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import pandas as pd

from adapt_vision.config import Settings
from adapt_vision.data.pipeline import research_index_path, research_version_id
from adapt_vision.data.split_lock import load_research_split, research_split_path
from adapt_vision.domain.data import ResearchSplitView
from adapt_vision.domain.errors import ArtifactMismatch
from adapt_vision.storage.manifest import Manifest, read_manifest, verify_manifest_files
from adapt_vision.storage.metadata import MetadataStore


@dataclass(frozen=True)
class BundleContents:
    root: Path  # raw/ dizini: manifest yolları buna görelidir
    view: ResearchSplitView
    index: pd.DataFrame
    manifest: Manifest


def build_research_bundle(settings: Settings, split_id: str) -> Path:
    with MetadataStore(settings.metadata_db) as store:
        version = store.get_dataset_version(research_version_id(split_id))
    if version is None:
        raise FileNotFoundError(f"önce `adapt prepare` çalıştırın: {split_id}")
    manifest_path = settings.data_root / version.manifest_uri
    manifest = read_manifest(manifest_path, expected_sha256=version.manifest_sha256)
    problems = verify_manifest_files(manifest, settings.raw_dir)
    if problems:
        raise ArtifactMismatch("ham dosyalar manifestle uyuşmuyor", {"problems": problems[:20]})
    out = settings.data_root / "bundles" / f"research_{split_id}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".zip.tmp")
    meta = {"split_id": split_id, "dataset_version": version.model_dump(mode="json")}
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("bundle.json", json.dumps(meta, indent=2, sort_keys=True))
        zf.write(research_split_path(settings, split_id), "research_split.json")
        zf.write(research_index_path(settings, split_id), "research_index.parquet")
        zf.write(manifest_path, "manifest.json")
        for entry in manifest.entries:
            zf.write(settings.raw_dir / PurePosixPath(entry.path), f"raw/{entry.path}")
    tmp.replace(out)
    return out


def extract_bundle(zip_path: Path, dest: Path) -> BundleContents:
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest)
    return open_bundle(dest)


def open_bundle(dest: Path) -> BundleContents:
    """Açılmış paketi her kullanımda yeniden doğrular (manifest + dosya hash'leri)."""
    meta = json.loads((dest / "bundle.json").read_text(encoding="utf-8"))
    manifest = read_manifest(dest / "manifest.json",
                             expected_sha256=meta["dataset_version"]["manifest_sha256"])
    problems = verify_manifest_files(manifest, dest / "raw")
    if problems:
        raise ArtifactMismatch("paket bütünlüğü bozuk", {"problems": problems[:20]})
    view = ResearchSplitView.model_validate_json((dest / "research_split.json").read_bytes())
    return BundleContents(dest / "raw", view, pd.read_parquet(dest / "research_index.parquet"),
                          manifest)
```
(`load_research_split` import'u kullanılmıyorsa ruff kaldırır.)

`src/adapt_vision/interfaces/cli.py` eklemeleri:
```python
@app.command("dedup-stats")
def dedup_stats_cmd(
    categories: Annotated[str, typer.Option(help="Virgülle ayrılmış kategoriler")],
    archive_sha256: Annotated[str, typer.Option()],
    acquired_at: Annotated[str, typer.Option(help="ISO 8601, saat dilimli")],
) -> None:
    """Eşik seçimi için kategori bazında en yakın komşu dHash mesafe dağılımı (sonuç görmeden)."""
    settings = Settings.from_env()
    with MetadataStore(settings.metadata_db) as store:
        ing = ingest_mvtec(settings, store, EventLog(settings.events_path),
                           categories.split(","), archive_sha256=archive_sha256,
                           acquired_at=datetime.fromisoformat(acquired_at), trace_id="dedup_stats")
    val = validate_index(settings.raw_dir, ing.index)
    dup = find_duplicates(settings.raw_dir, ing.index, max_distance=0, exclude=val.quarantined)
    stats = dup.groups.groupby("category").nn_distance.describe(
        percentiles=[0.01, 0.05, 0.1, 0.5])
    typer.echo(stats.to_markdown())


@app.command("prepare")
def prepare_cmd(
    categories: Annotated[str, typer.Option()],
    archive_sha256: Annotated[str, typer.Option()],
    acquired_at: Annotated[str, typer.Option()],
    seed: Annotated[int, typer.Option()],
    max_distance: Annotated[int, typer.Option()],
    split_id: Annotated[str, typer.Option()],
) -> None:
    """Alım → doğrulama → tekrar → split kilidi → araştırma sürümü (needs §6.1)."""
    settings = Settings.from_env()
    config = PrepareConfig(categories=tuple(categories.split(",")), archive_sha256=archive_sha256,
                           acquired_at=datetime.fromisoformat(acquired_at), seed=seed,
                           max_distance=max_distance, split_id=split_id)
    summary = prepare_mvtec(settings, config, trace_id=f"prepare_{split_id}",
                            now=datetime.now(UTC))
    typer.echo((summary.report_dir / "summary.md").read_text(encoding="utf-8"))


@app.command("bundle")
def bundle_cmd(split_id: Annotated[str, typer.Option()]) -> None:
    """Colab için final test içermeyen araştırma paketi (zip) üretir."""
    typer.echo(str(build_research_bundle(Settings.from_env(), split_id)))
```
Not: `prepare` iki kez farklı `now` ile çalıştırılırsa `locked_at` değişir ve kilit `IDEMPOTENCY_CONFLICT` verir — bu bilinçli: kilitli split yeniden üretilemez, yalnız yeni `split_id` ile yeni sürüm yaratılır.

- [ ] **Step 4: Testler ve lint** — Expected: PASS.

- [ ] **Step 5: Gerçek veride eşik kalibrasyonu (model sonucu yok)**
```powershell
$env:ADAPT_DATA_ROOT="C:/adapt-data"; $env:ADAPT_FINAL_ROOT="C:/adapt-final"
uv run adapt dedup-stats --categories tile,capsule,metal_nut --archive-sha256 cf4313b13603bec67abb49ca959488f7eedce2a9f7795ec54446c649ac98cd3d --acquired-at 2026-11-10T15:38:00+03:00
```
Kural (DEC-002'ye yazılır): `max_distance` = kategori bazında en yakın komşu mesafesinin **%1'lik dilimi ile 8'in küçüğü**, en az 0. Gerekçe: ayrı fiziksel parçaların doğal benzerliğini tekrar saymamak; birebir/neredeyse birebir kopyaları yakalamak. Değer ve gözlenen dağılım DEC-002'ye işlenir.

- [ ] **Step 6: DEC-002 yaz** — oranlar 0,4/0,2/0,4 (gerekçe: final ve dev_search'te kusur tipi başına ~8 örnek, dev_confirm ~4; resmi protokolden sapma notu), seed 42, `max_distance` değeri ve dağılım, split_id `split_mvtec3_v1`.

- [ ] **Step 7: Gerçek hazırlık ve paket**
```powershell
uv run adapt prepare --categories tile,capsule,metal_nut --archive-sha256 cf4313b1... --acquired-at 2026-11-10T15:38:00+03:00 --seed 42 --max-distance <DEC-002> --split-id split_mvtec3_v1
uv run adapt bundle --split-id split_mvtec3_v1
```
Expected: `summary.md` raporu; `C:/adapt-data/bundles/research_split_mvtec3_v1.zip`; `C:/adapt-final/splits/split_mvtec3_v1.json`. Rapor `docs/data_prep_split_mvtec3_v1.md` olarak kopyalanır (kimlik içermez).

- [ ] **Step 8: Commit** — `feat(data): uçtan uca hazırlık, araştırma paketi ve CLI; DEC-002`

---

### Task 8: `AnomalyModel` protokolü ve PatchCore adapter'ı (PB-15, FR-05, FR-06)

**API keşfi (2026-11-10, ayrı ortamda yapıldı):** `anomalib==2.7.0`, torch 2.15. `anomalib.models.image.patchcore.torch_model.PatchcoreModel(layers, backbone, pre_trained, num_neighbors)`; `train()` modunda `forward(x)` gömmeyi `embedding_store`'a ekler; `subsample_embedding(sampling_ratio)` k-center-greedy coreset ile `memory_bank`'i kurar; `eval()` modunda `forward(x)` → `InferenceBatch(pred_score (B,), anomaly_map (B,1,H,W))`. `state_dict` yükleme memory bank boyutunu korur (CPU spike'ında doğrulandı; ayrı skor 0,04 normal / 0,58 kusurlu).

**Sapma kaydı:** Anomalib'in Lightning ön işlemcisi (Resize 256 + CenterCrop 224) yerine kendi `resize_pad` ön işlememiz kullanılır: kenardaki küçük kusurlar kırpılmaz (needs §7.2) ve ısı haritası `map_to_original` ile orijinal koordinata döner (FR-06).

**Files:**
- Create: `src/adapt_vision/vision/__init__.py` (boş), `src/adapt_vision/vision/base.py`, `src/adapt_vision/vision/patchcore.py`
- Modify: `pyproject.toml` (`vision` extra: `torch>=2.4`, `torchvision>=0.19`, `anomalib==2.7.0`)
- Test: `tests/unit/test_patchcore_adapter.py` (`pytest.importorskip("anomalib")`)

**Interfaces:**
- Produces: `ModelOutput(score: float, anomaly_map: np.ndarray)` (harita orijinal H×W, `float32`); `FitReport(n_images, memory_bank_size, seconds)`; `AnomalyModel` Protocol (`family`, `fit(images) -> FitReport`, `predict(images) -> list[ModelOutput]`, `save(path) -> str`); `load_rgb(path) -> np.ndarray`; `PatchCoreConfig(backbone="wide_resnet50_2", layers=("layer2","layer3"), pre_trained=True, image_size=256, coreset_ratio=0.1, num_neighbors=9, batch_size=8, device="auto")`; `PatchCoreAdapter(config, *, seed)` + `.fit`, `.predict`, `.save(path) -> sha256`, `PatchCoreAdapter.load(path, *, seed)`, `.device`.

- [ ] **Step 1: `vision` extra'yı ekle ve kur** — `pyproject.toml`:
```toml
[project.optional-dependencies]
vision = ["torch>=2.4", "torchvision>=0.19", "anomalib==2.7.0"]
```
Run: `uv lock && uv sync --extra vision` · Expected: kurulum başarılı (yerelde CPU torch).

- [ ] **Step 2: Başarısız testi yaz** — `tests/unit/test_patchcore_adapter.py`:
```python
import numpy as np
import pytest

pytest.importorskip("anomalib")

from adapt_vision.vision.patchcore import PatchCoreAdapter, PatchCoreConfig  # noqa: E402
from tests.fixtures.synthetic import smooth_rgb  # noqa: E402

CFG = PatchCoreConfig(backbone="resnet18", pre_trained=False, image_size=64, coreset_ratio=0.25,
                      batch_size=4, device="cpu")


def _normal(seed):
    rng = np.random.default_rng(seed)
    base = np.full((48, 80, 3), 120, dtype=np.int16)
    return np.clip(base + rng.integers(-6, 7, base.shape), 0, 255).astype(np.uint8)


def _defect(seed):
    img = _normal(seed)
    img[16:32, 50:66] = 255
    return img


@pytest.fixture(scope="module")
def fitted():
    model = PatchCoreAdapter(CFG, seed=0)
    report = model.fit([_normal(i) for i in range(8)])
    return model, report


def test_fit_builds_memory_bank(fitted):
    _, report = fitted
    assert report.n_images == 8 and report.memory_bank_size > 0 and report.seconds >= 0


def test_defect_scores_higher_and_map_is_in_original_coordinates(fitted):
    """FR-05/FR-06: skor + orijinal koordinatlı ısı haritası."""
    model, _ = fitted
    normal, defect = model.predict([_normal(100), _defect(101)])
    assert defect.score > normal.score
    assert defect.anomaly_map.shape == (48, 80) and defect.anomaly_map.dtype == np.float32
    inside = defect.anomaly_map[16:32, 50:66].mean()
    outside = defect.anomaly_map[:, :30].mean()
    assert inside > outside


def test_save_load_roundtrip_and_determinism(fitted, tmp_path):
    model, _ = fitted
    sha = model.save(tmp_path / "m.pt")
    assert len(sha) == 64
    again = PatchCoreAdapter.load(tmp_path / "m.pt", seed=0)
    imgs = [_defect(5), smooth_rgb(3, (80, 48))]
    a = [o.score for o in model.predict(imgs)]
    b = [o.score for o in again.predict(imgs)]
    assert np.allclose(a, b)
    twin = PatchCoreAdapter(CFG, seed=0)
    twin.fit([_normal(i) for i in range(8)])
    assert np.allclose([o.score for o in twin.predict(imgs)], a)


def test_predict_before_fit_fails():
    with pytest.raises(RuntimeError, match="fit"):
        PatchCoreAdapter(CFG, seed=0).predict([_normal(0)])
```

- [ ] **Step 3: Başarısız olduğunu gör** — Expected: `ModuleNotFoundError: adapt_vision.vision`.

- [ ] **Step 4: Implementasyon**

`src/adapt_vision/vision/base.py`:
```python
"""Görsel anomali modeli sözleşmesi (ADR-001). Domain/politika katmanları yalnız bunu görür."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class ModelOutput:
    score: float  # anomali skoru; olasılık değildir (needs §2.1)
    anomaly_map: np.ndarray  # orijinal görüntü koordinatlarında (H, W) float32


@dataclass(frozen=True)
class FitReport:
    n_images: int
    memory_bank_size: int
    seconds: float


class AnomalyModel(Protocol):
    family: str

    def fit(self, images: Sequence[np.ndarray]) -> FitReport: ...

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]: ...

    def save(self, path: Path) -> str: ...


def load_rgb(path: Path) -> np.ndarray:
    with Image.open(path) as img:
        return np.asarray(img.convert("RGB"))
```

`src/adapt_vision/vision/patchcore.py`:
```python
"""Anomalib PatchCore adapter'ı (ADR-001, needs §7.1 [S4]).

Ön işleme kendi `resize_pad` dönüşümümüzdür (kırpma yok); ısı haritası orijinal
koordinatlara geri eşlenir. Memory bank kurulumu fit maliyetine dahildir (needs §7.1).
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import torch
from anomalib.models.image.patchcore.torch_model import PatchcoreModel
from PIL import Image

from adapt_vision.data.transforms import PadInfo, ResizePadSpec, map_to_original, resize_pad
from adapt_vision.domain.base import DomainModel
from adapt_vision.storage.hashing import sha256_file
from adapt_vision.vision.base import FitReport, ModelOutput

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


class PatchCoreConfig(DomainModel):
    backbone: str = "wide_resnet50_2"
    layers: tuple[str, ...] = ("layer2", "layer3")
    pre_trained: bool = True
    image_size: int = 256
    coreset_ratio: float = 0.1
    num_neighbors: int = 9
    batch_size: int = 8
    device: str = "auto"


def _resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


class PatchCoreAdapter:
    family = "patchcore"

    def __init__(self, config: PatchCoreConfig, *, seed: int) -> None:
        self.config = config
        self.seed = seed
        self.device = _resolve_device(config.device)
        torch.manual_seed(seed)
        self._model = PatchcoreModel(
            layers=list(config.layers), backbone=config.backbone,
            pre_trained=config.pre_trained, num_neighbors=config.num_neighbors,
        ).to(self.device)
        self._fitted = False
        mean = torch.tensor(IMAGENET_MEAN).view(1, 3, 1, 1)
        std = torch.tensor(IMAGENET_STD).view(1, 3, 1, 1)
        self._mean, self._std = mean.to(self.device), std.to(self.device)

    def _batches(self, images: Sequence[np.ndarray]):
        spec = ResizePadSpec(target=self.config.image_size)
        for start in range(0, len(images), self.config.batch_size):
            tensors, infos = [], []
            for arr in images[start: start + self.config.batch_size]:
                padded, info = resize_pad(Image.fromarray(arr).convert("RGB"), spec, is_mask=False)
                tensors.append(torch.from_numpy(np.asarray(padded, dtype=np.float32) / 255.0))
                infos.append(info)
            x = torch.stack(tensors).permute(0, 3, 1, 2).to(self.device)
            yield (x - self._mean) / self._std, infos

    def fit(self, images: Sequence[np.ndarray]) -> FitReport:
        if not images:
            raise ValueError("fit için en az bir normal görüntü gerekli")
        start = time.perf_counter()
        torch.manual_seed(self.seed)
        self._model.train()
        with torch.no_grad():
            for x, _ in self._batches(images):
                self._model(x)
            self._model.subsample_embedding(sampling_ratio=self.config.coreset_ratio)
        self._model.eval()
        self._fitted = True
        if self.device.type == "cuda":
            torch.cuda.synchronize()
        return FitReport(len(images), int(self._model.memory_bank.shape[0]),
                         time.perf_counter() - start)

    def predict(self, images: Sequence[np.ndarray]) -> list[ModelOutput]:
        if not self._fitted:
            raise RuntimeError("predict öncesi fit (veya load) gerekli")
        outputs: list[ModelOutput] = []
        with torch.no_grad():
            for x, infos in self._batches(images):
                batch = self._model(x)
                scores = batch.pred_score.detach().float().cpu().numpy().reshape(-1)
                maps = batch.anomaly_map.detach().float().cpu().numpy()[:, 0]
                outputs += [ModelOutput(float(s), self._to_original(m, info))
                            for s, m, info in zip(scores, maps, infos, strict=True)]
        return outputs

    @staticmethod
    def _to_original(amap: np.ndarray, info: PadInfo) -> np.ndarray:
        return map_to_original(amap, info, nearest=False).astype(np.float32)

    def save(self, path: Path) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"config": self.config.model_dump(mode="json"),
                    "state_dict": self._model.state_dict()}, path)
        return sha256_file(path)

    @classmethod
    def load(cls, path: Path, *, seed: int) -> PatchCoreAdapter:
        payload = torch.load(path, map_location="cpu", weights_only=True)
        config = PatchCoreConfig.model_validate(payload["config"])
        adapter = cls(config.model_copy(update={"pre_trained": False}), seed=seed)
        adapter.config = config
        adapter._model.load_state_dict(payload["state_dict"])
        adapter._model.to(adapter.device).eval()
        adapter._fitted = True
        return adapter
```
(Yüklemede `pre_trained=False`: ağırlıklar state_dict'ten gelir, ağ indirmesi gerekmez; kaydedilen config ise korunur.)

- [ ] **Step 5: Testler ve lint** — Expected: PASS (yerelde CPU, birkaç saniye).
- [ ] **Step 6: Commit** — `feat(vision): AnomalyModel sözleşmesi ve Anomalib PatchCore adapter'ı (PB-15)`

---

### Task 9: Metrikler ve hata profili (PB-16, FR-07, needs §7.3, §13)

**Files:**
- Create: `src/adapt_vision/evaluation/__init__.py` (boş), `src/adapt_vision/evaluation/metrics.py`, `src/adapt_vision/analysis/__init__.py` (boş), `src/adapt_vision/analysis/error_profile.py`
- Test: `tests/unit/test_metrics.py`, `tests/unit/test_error_profile.py`

**Interfaces:**
- Produces: `image_auroc(labels, scores) -> float` (tek sınıfta `ValueError`), `threshold_max_f1(labels, scores) -> float`, `confusion_at(labels, scores, threshold) -> dict[str, int]` (`tp, fp, tn, fn`); `error_profile(pred: pd.DataFrame, threshold: float) -> pd.DataFrame` — girdi sütunları `category, source_label, label (0/1), score`; çıktı `category, source_label, n, n_positive, fp, fn, fp_rate, fn_rate`.

- [ ] **Step 1: Başarısız testler**

`tests/unit/test_metrics.py`:
```python
import numpy as np
import pytest

from adapt_vision.evaluation.metrics import confusion_at, image_auroc, threshold_max_f1


def test_auroc_hand_computed_examples():
    assert image_auroc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]) == pytest.approx(0.75)
    assert image_auroc([0, 1], [0.5, 0.5]) == pytest.approx(0.5)      # eşitlik yarım sayılır
    assert image_auroc([1, 1, 0], [0.9, 0.8, 0.1]) == pytest.approx(1.0)
    assert image_auroc([1, 0], [0.1, 0.9]) == pytest.approx(0.0)


def test_auroc_matches_pairwise_definition_on_random_data():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 200)
    s = rng.normal(size=200) + y
    pos, neg = s[y == 1], s[y == 0]
    pairwise = ((pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])).mean()
    assert image_auroc(y, s) == pytest.approx(pairwise)


@pytest.mark.parametrize("labels", [[0, 0, 0], [1, 1]])
def test_auroc_undefined_for_single_class(labels):
    """needs §21: tek sınıfta tanımsız değer açıkça hata verir."""
    with pytest.raises(ValueError, match="tanımsız"):
        image_auroc(labels, [0.1] * len(labels))


def test_threshold_and_confusion():
    y, s = [0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]
    t = threshold_max_f1(y, s)
    assert t == pytest.approx(0.35)
    assert confusion_at(y, s, t) == {"tp": 2, "fp": 1, "tn": 1, "fn": 0}
    with pytest.raises(ValueError):
        image_auroc([0, 2], [0.1, 0.2])
    with pytest.raises(ValueError):
        image_auroc([0, 1], [0.1, float("nan")])
```

`tests/unit/test_error_profile.py`:
```python
import pandas as pd
import pytest

from adapt_vision.analysis.error_profile import error_profile


def test_error_profile_counts_fp_fn_per_subgroup():
    pred = pd.DataFrame({
        "category": ["tile"] * 6,
        "source_label": ["good", "good", "good", "crack", "crack", "oil"],
        "label": [0, 0, 0, 1, 1, 1],
        "score": [0.1, 0.6, 0.2, 0.9, 0.3, 0.7],
    })
    prof = error_profile(pred, threshold=0.5).set_index("source_label")
    assert prof.loc["good", ["n", "fp", "fn"]].tolist() == [3, 1, 0]
    assert prof.loc["good", "fp_rate"] == pytest.approx(1 / 3)
    assert pd.isna(prof.loc["good", "fn_rate"])
    assert prof.loc["crack", ["n", "n_positive", "fn"]].tolist() == [2, 2, 1]
    assert prof.loc["oil", "fn_rate"] == 0.0
```

- [ ] **Step 2: Başarısız olduğunu gör.**

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/evaluation/metrics.py`:
```python
"""Görüntü düzeyi metrikler (needs §13). Eşik yalnız geliştirme verisinde seçilir (§7.2)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

ArrayLike = Sequence[float] | np.ndarray


def _validate(labels: ArrayLike, scores: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    y = np.asarray(labels)
    s = np.asarray(scores, dtype=float)
    if y.shape != s.shape or y.ndim != 1:
        raise ValueError("labels ve scores aynı uzunlukta tek boyutlu olmalı")
    if not set(np.unique(y).tolist()) <= {0, 1}:
        raise ValueError("labels yalnız 0/1 içermeli")
    if not np.isfinite(s).all():
        raise ValueError("scores sonlu olmalı")
    return y.astype(int), s


def image_auroc(labels: ArrayLike, scores: ArrayLike) -> float:
    """Mann–Whitney U ile AUROC; eşit skorlar yarım sayılır."""
    y, s = _validate(labels, scores)
    n_pos, n_neg = int(y.sum()), int((1 - y).sum())
    if n_pos == 0 or n_neg == 0:
        raise ValueError("AUROC tek sınıfta tanımsız")
    ranks = pd.Series(s).rank(method="average").to_numpy()
    u = ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2
    return float(u / (n_pos * n_neg))


def confusion_at(labels: ArrayLike, scores: ArrayLike, threshold: float) -> dict[str, int]:
    y, s = _validate(labels, scores)
    pred = s >= threshold
    return {"tp": int((pred & (y == 1)).sum()), "fp": int((pred & (y == 0)).sum()),
            "tn": int((~pred & (y == 0)).sum()), "fn": int((~pred & (y == 1)).sum())}


def threshold_max_f1(labels: ArrayLike, scores: ArrayLike) -> float:
    """F1'i en büyükleyen en küçük skor eşiği (yalnız dev bölmeleri için)."""
    y, s = _validate(labels, scores)
    best_t, best_f1 = float(np.unique(s)[0]), -1.0
    for t in np.unique(s):
        c = confusion_at(y, s, float(t))
        denom = 2 * c["tp"] + c["fp"] + c["fn"]
        f1 = 2 * c["tp"] / denom if denom else 0.0
        if f1 > best_f1:
            best_t, best_f1 = float(t), f1
    return best_t
```

`src/adapt_vision/analysis/error_profile.py`:
```python
"""Alt grup FP/FN profili (needs §7.3). Az örnekli gruplar sayılarıyla raporlanır."""

from __future__ import annotations

import numpy as np
import pandas as pd

PROFILE_COLUMNS = ["category", "source_label", "n", "n_positive", "fp", "fn", "fp_rate", "fn_rate"]


def error_profile(pred: pd.DataFrame, threshold: float) -> pd.DataFrame:
    df = pred.assign(
        predicted=pred["score"] >= threshold,
        positive=pred["label"] == 1,
    )
    df = df.assign(fp=df.predicted & ~df.positive, fn=~df.predicted & df.positive)
    out = df.groupby(["category", "source_label"], sort=True).agg(
        n=("label", "size"), n_positive=("positive", "sum"), fp=("fp", "sum"), fn=("fn", "sum")
    ).reset_index()
    n_negative = out.n - out.n_positive
    out["fp_rate"] = np.where(n_negative > 0, out.fp / n_negative.where(n_negative > 0), np.nan)
    out["fn_rate"] = np.where(out.n_positive > 0, out.fn / out.n_positive.where(out.n_positive > 0),
                              np.nan)
    return out[PROFILE_COLUMNS].astype({"n": int, "n_positive": int, "fp": int, "fn": int})
```

- [ ] **Step 4: Testler ve lint** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(evaluation): image-AUROC, max-F1 eşiği ve FP/FN hata profili`

---

### Task 10: Colab baseline koşusu (PB-16)

**Files:**
- Create: `src/adapt_vision/execution/baseline.py`, `notebooks/colab_baseline.ipynb`
- Modify: `src/adapt_vision/interfaces/cli.py` (`baseline` komutu)
- Test: `tests/integration/test_baseline.py` (`pytest.importorskip("anomalib")`)

**Interfaces:**
- Consumes: `extract_bundle`/`BundleContents`, `PatchCoreAdapter`, `load_rgb`, metrikler, `error_profile`, `ModelVersion`, `Prediction`, `capture_environment`.
- Produces: `run_baseline(contents: BundleContents, *, category: str, config: PatchCoreConfig, seed: int, out_dir: Path) -> dict[str, Any]` (metrics sözlüğü). Çıktılar: `predictions.parquet`, `predictions.jsonl` (`Prediction`), `maps/<asset_id>.npy` (float16), `model.pt`, `model_version.json`, `metrics.json`, `error_profile.csv` (eşik tanımlıysa). Yalnız `train` ve `dev_search` kullanılır; `dev_confirm` dokunulmaz.

- [ ] **Step 1: Başarısız entegrasyon testi** — `tests/integration/test_baseline.py`:
```python
import json
from datetime import UTC, datetime

import pandas as pd
import pytest

pytest.importorskip("anomalib")

from adapt_vision.data.bundle import build_research_bundle, extract_bundle  # noqa: E402
from adapt_vision.data.pipeline import PrepareConfig, prepare_mvtec  # noqa: E402
from adapt_vision.domain.vision import ModelVersion  # noqa: E402
from adapt_vision.execution.baseline import run_baseline  # noqa: E402
from adapt_vision.vision.patchcore import PatchCoreConfig  # noqa: E402

AT = datetime(2026, 11, 10, tzinfo=UTC)
CFG = PatchCoreConfig(backbone="resnet18", pre_trained=False, image_size=32, coreset_ratio=0.5,
                      batch_size=4, device="cpu")


@pytest.fixture
def contents(mvtec_settings, tmp_path):
    prepare_mvtec(mvtec_settings, PrepareConfig(
        categories=("bottle", "metal_nut"), archive_sha256="c" * 64, acquired_at=AT, seed=42,
        max_distance=4, split_id="split_b"), trace_id="t", now=AT)
    return extract_bundle(build_research_bundle(mvtec_settings, "split_b"), tmp_path / "bundle")


def test_baseline_writes_traceable_outputs(contents, tmp_path):
    out = tmp_path / "run_bottle"
    metrics = run_baseline(contents, category="bottle", config=CFG, seed=0, out_dir=out)
    assert metrics["split_used"] == "dev_search" and metrics["n_train"] == 3
    assert metrics["n_pos"] >= 1 and metrics["n_neg"] >= 1
    assert 0.0 <= metrics["image_auroc"] <= 1.0
    preds = pd.read_parquet(out / "predictions.parquet")
    assert set(preds.columns) >= {"asset_id", "category", "source_label", "label", "score"}
    assert all((out / "maps" / f"{a}.npy").is_file() for a in preds.asset_id)
    mv = ModelVersion.model_validate_json((out / "model_version.json").read_text(encoding="utf-8"))
    assert mv.threshold_source == "dev_search" and mv.weights_sha256 == metrics["weights_sha256"]
    saved = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert saved["dataset_version"] == contents.manifest.manifest_id
    assert saved["research_split_sha256"] == contents.view.full_split_sha256
    assert (out / "error_profile.csv").is_file()


def test_single_class_dev_split_reports_undefined_auroc(contents, tmp_path):
    """needs §21: tek sınıflı değerlendirmede AUROC uydurulmaz."""
    metrics = run_baseline(contents, category="metal_nut", config=CFG, seed=0,
                           out_dir=tmp_path / "run_nut")
    assert metrics["image_auroc"] is None and "tek sınıf" in metrics["auroc_undefined_reason"]
    assert metrics["threshold"] is None
```

- [ ] **Step 2: Başarısız olduğunu gör.**

- [ ] **Step 3: Implementasyon** — `src/adapt_vision/execution/baseline.py`:
```python
"""Baseline koşusu: train'de fit, yalnız dev_search'te değerlendirme (needs §5.3, §7.3, §12.4)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from adapt_vision.analysis.error_profile import error_profile
from adapt_vision.data.bundle import BundleContents
from adapt_vision.domain.enums import Split, TopLabel
from adapt_vision.domain.vision import ModelVersion, Prediction
from adapt_vision.evaluation.metrics import confusion_at, image_auroc, threshold_max_f1
from adapt_vision.execution.environment import capture_environment
from adapt_vision.storage.atomic import json_bytes
from adapt_vision.storage.hashing import content_id, sha256_json
from adapt_vision.vision.base import load_rgb
from adapt_vision.vision.patchcore import PatchCoreAdapter, PatchCoreConfig


def run_baseline(
    contents: BundleContents, *, category: str, config: PatchCoreConfig, seed: int, out_dir: Path
) -> dict[str, Any]:
    idx = contents.index[contents.index.category == category]
    train = idx[idx.split == Split.TRAIN.value].sort_values("asset_id")
    dev = idx[idx.split == Split.DEV_SEARCH.value].sort_values("asset_id")
    if train.empty or dev.empty:
        raise ValueError(f"{category}: train veya dev_search boş")
    split_id = contents.view.split.id
    run_id = content_id("run", split_id, category, "patchcore",
                        sha256_json(config.model_dump(mode="json")), str(seed))
    out_dir.mkdir(parents=True, exist_ok=True)

    model = PatchCoreAdapter(config, seed=seed)
    fit = model.fit([load_rgb(contents.root / u) for u in train.raw_uri])
    started = datetime.now(UTC)
    outputs = model.predict([load_rgb(contents.root / u) for u in dev.raw_uri])
    predict_seconds = (datetime.now(UTC) - started).total_seconds()

    labels = (dev.top_label == TopLabel.ANOMALY.value).astype(int).to_numpy()
    scores = np.array([o.score for o in outputs])
    preds = dev[["asset_id", "category", "source_label"]].assign(label=labels, score=scores)
    preds.to_parquet(out_dir / "predictions.parquet", index=False)
    (out_dir / "maps").mkdir(exist_ok=True)
    weights_sha = model.save(out_dir / "model.pt")

    n_pos, n_neg = int(labels.sum()), int(len(labels) - labels.sum())
    auroc = threshold = confusion = None
    reason = None
    if n_pos and n_neg:
        auroc = image_auroc(labels, scores)
        threshold = threshold_max_f1(labels, scores)
        confusion = confusion_at(labels, scores, threshold)
        error_profile(preds, threshold).to_csv(out_dir / "error_profile.csv", index=False)
    else:
        reason = f"dev_search tek sınıf içeriyor (pozitif={n_pos}, negatif={n_neg})"

    model_id = content_id("model", run_id)
    mv = ModelVersion(
        id=model_id, run_id=run_id, family="patchcore", weights_uri="model.pt",
        weights_sha256=weights_sha,
        preprocessing={"transform": "resize_pad_v1", "image_size": config.image_size,
                       "normalization": "imagenet", **config.model_dump(mode="json")},
        threshold=threshold, threshold_source="dev_search" if threshold is not None else None,
        created_at=started,
    )
    (out_dir / "model_version.json").write_bytes(json_bytes(mv.model_dump(mode="json")))
    with (out_dir / "predictions.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row, out in zip(preds.itertuples(index=False), outputs, strict=True):
            map_uri = f"maps/{row.asset_id}.npy"
            np.save(out_dir / map_uri, out.anomaly_map.astype(np.float16))
            p = Prediction(id=content_id("pred", model_id, row.asset_id), asset_id=row.asset_id,
                           model_id=model_id, score=float(row.score), map_uri=map_uri)
            fh.write(json.dumps(p.model_dump(mode="json"), sort_keys=True) + "\n")

    metrics: dict[str, Any] = {
        "run_id": run_id, "model_id": model_id, "category": category, "seed": seed,
        "split_id": split_id, "split_used": Split.DEV_SEARCH.value,
        "dataset_version": contents.manifest.manifest_id,
        "research_split_sha256": contents.view.full_split_sha256,
        "n_train": len(train), "n_dev": len(dev), "n_pos": n_pos, "n_neg": n_neg,
        "image_auroc": auroc, "auroc_undefined_reason": reason, "threshold": threshold,
        "confusion": confusion, "memory_bank_size": fit.memory_bank_size,
        "fit_seconds": fit.seconds, "predict_seconds": predict_seconds,
        "weights_sha256": weights_sha, "config": config.model_dump(mode="json"),
        "environment": capture_environment(),
    }
    (out_dir / "metrics.json").write_bytes(json_bytes(metrics))
    return metrics
```
(`research_split_sha256` alanı araştırma görünümünün taahhüt ettiği tam split hash'idir; testteki ilgili satır bunu doğrular.)

CLI ekleme (`interfaces/cli.py`):
```python
@app.command("baseline")
def baseline_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi")],
    category: Annotated[str, typer.Option()],
    out: Annotated[Path, typer.Option()],
    seed: Annotated[int, typer.Option()] = 0,
) -> None:
    """PatchCore baseline'ı (train → dev_search)."""
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.execution.baseline import run_baseline
    from adapt_vision.vision.patchcore import PatchCoreConfig

    contents = open_bundle(bundle_dir)
    metrics = run_baseline(contents, category=category, config=PatchCoreConfig(), seed=seed,
                           out_dir=out)
    typer.echo(json.dumps({k: metrics[k] for k in ("category", "image_auroc", "n_pos", "n_neg",
                                                    "fit_seconds")}, indent=2))
```
(torch'u yalnız bu komut çağrıldığında içe aktarmak için yerel import; çekirdek CLI torch'suz çalışır.)

- [ ] **Step 4: Colab notebook'u** — `notebooks/colab_baseline.ipynb`, hücreler: (1) markdown amaç + önkoşul (`research_split_mvtec3_v1.zip` Drive'da `adapt-vision/bundles/`); (2) kurulum hücresi `colab_pilot.ipynb` 1. hücresiyle aynı, kurulum satırı `pip install -q REPO_DIR "anomalib==2.7.0"` (Colab'ın önceden kurulu torch'u korunur); (3) paketi `/content/bundle` altına `extract_bundle` ile aç ve doğrula; (4) üç kategori için `run_baseline(..., config=PatchCoreConfig(), seed=0, out_dir=DRIVE/runs/baseline_patchcore_seed0/<kategori>)`, özet tabloyu yazdır; (5) markdown: `metrics.json` dosyalarını paylaşma talimatı.

- [ ] **Step 5: Testler ve lint** — Expected: PASS.
- [ ] **Step 6: Commit** — `feat(execution): PatchCore baseline koşusu, CLI ve Colab notebook'u (PB-16)`
- [ ] **Step 7 (PO, Colab):** `research_split_mvtec3_v1.zip` Drive'a yüklenir, `colab_baseline.ipynb` T4'te çalıştırılır; `metrics.json` çıktıları `docs/scrum/sprint-2/baseline_results.md`'ye işlenir. **Bunlar yalnız dev_search sonuçlarıdır; final test değildir.**

---

### Task 11: LLM sağlayıcı kararı (PB-17, ADR-009)

**Files:** Create `docs/decisions/ADR-009-llm-provider-profile.md`; Modify `docs/decisions/ADR-005-llm-adapter.md` (açık karar → ADR-009 bağlantısı).

- [ ] **Step 1:** ADR-009 içeriği: sağlayıcı Anthropic; rol başına model katmanı (akıl yürütme ağırlıklı roller — Supervisor, Failure Analysis, Validation — için daha yetenekli model; yüksek hacimli/özetleyici roller için küçük model); kesin model kimlikleri S4'te `claude-api` referansıyla doğrulanıp `configs/` altında sabitlenir; veri paylaşım profili `public_benchmark`: MVTec AD görüntüleri ve türev özetler gönderilebilir (CC BY-NC-SA, ticari olmayan araştırma), `confidential` profilde yalnız yapılandırılmış sayısal özetler; final test verisi/metrikleri hiçbir profilde LLM'e gönderilmez; token bütçesi S3 pilotunda ölçülür; tüm çağrılar model kimliği + prompt sürümü + kullanım + yanıt ile kaydedilir; LLM'siz kural tabanlı fallback zorunlu (B6, testler).
- [ ] **Step 2: Commit** — `docs: ADR-009 LLM sağlayıcı ve veri paylaşım profili (PB-17)`

---

### Task 12: Sprint kapanışı

- [ ] `uv run pytest --cov=adapt_vision -q`, `uv run ruff check .`, `graphify update .`, `graphify god-nodes`
- [ ] `docs/scrum/sprint-2/review.md`, `retro.md`; backlog durumları; `main`'e `--no-ff` birleştirme, `sprint-2` etiketi, push.
