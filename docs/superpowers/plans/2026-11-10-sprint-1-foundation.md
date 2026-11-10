# Sprint 1 — Temel Altyapı Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sonraki tüm sprintlerin dayanacağı test edilmiş temel: kilitli proje ortamı, domain sözleşmeleri, hash/manifest/olay/metadata depolama çekirdeği, final test erişim kapısı, MVTec kapsam tarayıcısı, Colab pilot düzeneği ve tez protokol belgeleri.

**Architecture:** `src/adapt_vision` altında katmanlı modüler monolit (spec §2). `domain` hiçbir iç pakete bağlı değildir; `storage` ve `data` domain'i kullanır; `interfaces/cli.py` en üst katmandır. Tüm kalıcı yazımlar atomik/append-only ve içerik hash'lidir.

**Tech Stack:** Python 3.12, uv, Pydantic 2, NumPy, Pandas, Pillow, Typer, SQLite (stdlib), pytest, ruff.

**Spec:** `docs/superpowers/specs/2026-11-10-adapt-vision-design.md` (gereksinimler: `needs.md`)

## Global Constraints

- Python `>=3.12,<3.13`; bağımlılıklar yalnız `pyproject.toml` + `uv.lock` ile (ADR-007). Torch/Anomalib bu sprintte eklenmez.
- Domain modelleri `extra="forbid"`, `frozen=True`, `schema_version="1.0"`.
- Tüm zamanlar timezone-aware ve UTC'ye normalize edilir; naive datetime reddedilir (needs §16.1).
- Hata kodları tam olarak: `INVALID_SCHEMA`, `QUALITY_BLOCKED`, `SPLIT_VIOLATION`, `BUDGET_EXCEEDED`, `INSUFFICIENT_EVIDENCE`, `TOOL_TIMEOUT`, `ARTIFACT_MISMATCH`, `IDEMPOTENCY_CONFLICT` (needs §17).
- Etiketler tam olarak: üst `normal|anomaly|unknown`; alt `crack|corrosion|deformation|scratch|other|unknown_anomaly` (needs §5.2).
- Split adları tam olarak: `train|dev_search|dev_confirm|final_test` (needs §5.3).
- Veri kökü `ADAPT_DATA_ROOT`; bulut senkronize klasörde ise reddedilir (override `ADAPT_ALLOW_SYNCED=1`); `ADAPT_FINAL_ROOT` veri köküyle iç içe olamaz (ADR-004).
- Her komut proje kökünden: `uv run pytest`, `uv run ruff check .`.
- Kod yorumları ve kullanıcıya dönük mesajlar Türkçe; tanımlayıcılar İngilizce.

---

### Task 1: Proje iskeleti ve çalışma zamanı ayarları (PB-01)

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `.gitattributes`, `.env.example`, `src/adapt_vision/__init__.py`, `src/adapt_vision/config.py`
- Test: `tests/unit/test_config.py`

**Interfaces:**
- Produces: `adapt_vision.config.Settings` (`data_root: Path`, `final_root: Path | None`, `Settings.from_env(env: Mapping[str, str] | None = None) -> Settings`, özellikler `raw_dir`, `quarantine_dir`, `curated_dir`, `manifests_dir`, `artifacts_dir`, `metadata_db`, `events_path`), `ConfigError(ValueError)`, `is_cloud_synced(path: Path) -> bool`.

- [ ] **Step 1: Proje dosyalarını oluştur**

`pyproject.toml`:
```toml
[project]
name = "adapt-vision"
version = "0.1.0"
description = "Data-Aware Multi-Agent Adaptive Experimentation for Industrial Visual Anomaly Detection"
requires-python = ">=3.12,<3.13"
dependencies = [
    "numpy>=1.26",
    "pandas>=2.2",
    "pillow>=10.0",
    "pyarrow>=15.0",
    "pydantic>=2.7",
    "typer>=0.12",
]

[project.scripts]
adapt = "adapt_vision.interfaces.cli:app"

[dependency-groups]
dev = ["pytest>=8.0", "pytest-cov>=5.0", "ruff>=0.6"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/adapt_vision"]

[tool.pytest.ini_options]
testpaths = ["tests"]
markers = ["gpu: GPU gerektirir; Colab smoke notebook'unda koşar"]
addopts = "-m 'not gpu'"

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

`.gitignore`:
```gitignore
.venv/
__pycache__/
*.pyc
*.egg-info/
.pytest_cache/
.ruff_cache/
.coverage
htmlcov/
.env
data/
artifacts/
mlruns/
graphify-out/cache/
```

`.gitattributes` (hash kararlılığı için satır sonları sabit):
```gitattributes
* text=auto eol=lf
*.png binary
*.jpg binary
*.ipynb text eol=lf
```

`.env.example`:
```dotenv
# Veri kökü: git ve OneDrive DIŞINDA olmalı (ADR-004)
ADAPT_DATA_ROOT=C:/adapt-data
# Final test kökü: yalnız evaluator profili erişir; ADAPT_DATA_ROOT ile iç içe olamaz
ADAPT_FINAL_ROOT=C:/adapt-final
# Bulut senkronize klasöre bilinçli izin (önerilmez)
# ADAPT_ALLOW_SYNCED=1
```

`src/adapt_vision/__init__.py`:
```python
"""ADAPT-Vision AI araştırma prototipi."""

__version__ = "0.1.0"
```

- [ ] **Step 2: Başarısız testi yaz** — `tests/unit/test_config.py`:
```python
import pytest

from adapt_vision.config import ConfigError, Settings, is_cloud_synced


def test_from_env_requires_data_root():
    with pytest.raises(ConfigError, match="ADAPT_DATA_ROOT"):
        Settings.from_env({})


def test_from_env_builds_layout_paths(tmp_path):
    s = Settings.from_env({"ADAPT_DATA_ROOT": str(tmp_path / "d")})
    assert s.raw_dir == tmp_path / "d" / "raw"
    assert s.quarantine_dir == tmp_path / "d" / "quarantine"
    assert s.metadata_db == tmp_path / "d" / "metadata.sqlite"
    assert s.final_root is None


def test_rejects_cloud_synced_data_root(tmp_path):
    with pytest.raises(ConfigError, match="senkronize"):
        Settings.from_env({"ADAPT_DATA_ROOT": str(tmp_path / "OneDrive" / "d")})


def test_synced_override_is_explicit(tmp_path):
    s = Settings.from_env(
        {"ADAPT_DATA_ROOT": str(tmp_path / "OneDrive" / "d"), "ADAPT_ALLOW_SYNCED": "1"}
    )
    assert is_cloud_synced(s.data_root)


def test_final_root_cannot_nest_with_data_root(tmp_path):
    with pytest.raises(ConfigError, match="iç içe"):
        Settings.from_env(
            {"ADAPT_DATA_ROOT": str(tmp_path / "d"), "ADAPT_FINAL_ROOT": str(tmp_path / "d" / "f")}
        )
```

- [ ] **Step 3: Ortamı kur ve testin başarısız olduğunu gör**

Run: `uv sync` ardından `uv run pytest tests/unit/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'adapt_vision.config'`

- [ ] **Step 4: Implementasyonu yaz** — `src/adapt_vision/config.py`:
```python
"""Çalışma zamanı ayarları ve veri kökü koruması (ADR-004)."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

SYNCED_FOLDER_MARKERS = ("onedrive", "dropbox", "google drive", "icloud")


class ConfigError(ValueError):
    """Geçersiz veya eksik çalışma zamanı ayarı."""


def is_cloud_synced(path: Path) -> bool:
    parts = (part.lower() for part in path.resolve().parts)
    return any(marker in part for part in parts for marker in SYNCED_FOLDER_MARKERS)


def _nested(a: Path, b: Path) -> bool:
    a, b = a.resolve(), b.resolve()
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)

    data_root: Path
    final_root: Path | None = None

    @model_validator(mode="after")
    def _roots_are_separate(self) -> Settings:
        if self.final_root is not None and _nested(self.final_root, self.data_root):
            raise ValueError("ADAPT_FINAL_ROOT ve ADAPT_DATA_ROOT iç içe olamaz (needs §19.2)")
        return self

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if env is None else env
        raw = env.get("ADAPT_DATA_ROOT", "").strip()
        if not raw:
            raise ConfigError("ADAPT_DATA_ROOT ayarlı değil; .env.example dosyasına bakın")
        data_root = Path(raw)
        final_raw = env.get("ADAPT_FINAL_ROOT", "").strip()
        final_root = Path(final_raw) if final_raw else None
        if env.get("ADAPT_ALLOW_SYNCED", "") != "1":
            for path in (data_root, final_root):
                if path is not None and is_cloud_synced(path):
                    raise ConfigError(
                        f"{path} bulut senkronize bir klasörde; hash bütünlüğü için "
                        "dışarı taşıyın (ADR-004)"
                    )
        try:
            return cls(data_root=data_root, final_root=final_root)
        except ValidationError as exc:
            raise ConfigError(str(exc)) from exc

    @property
    def raw_dir(self) -> Path:
        return self.data_root / "raw"

    @property
    def quarantine_dir(self) -> Path:
        return self.data_root / "quarantine"

    @property
    def curated_dir(self) -> Path:
        return self.data_root / "curated"

    @property
    def manifests_dir(self) -> Path:
        return self.data_root / "manifests"

    @property
    def artifacts_dir(self) -> Path:
        return self.data_root / "artifacts"

    @property
    def metadata_db(self) -> Path:
        return self.data_root / "metadata.sqlite"

    @property
    def events_path(self) -> Path:
        return self.data_root / "events.jsonl"
```

- [ ] **Step 5: Testlerin geçtiğini doğrula**

Run: `uv run pytest tests/unit/test_config.py -v`
Expected: 5 passed

- [ ] **Step 6: Commit**
```bash
git add pyproject.toml uv.lock .gitignore .gitattributes .env.example src tests
git commit -m "feat(core): proje iskeleti ve veri kökü korumalı ayarlar (PB-01)"
```

---

### Task 2: Domain temel tipleri, enum'lar ve hata kodları (PB-02)

**Files:**
- Create: `src/adapt_vision/domain/__init__.py` (boş), `src/adapt_vision/domain/base.py`, `src/adapt_vision/domain/enums.py`, `src/adapt_vision/domain/errors.py`
- Test: `tests/unit/test_domain_base.py`

**Interfaces:**
- Produces: `DomainModel` (pydantic BaseModel; `schema_version: Literal["1.0"]`), tipler `UtcDatetime`, `Sha256`, `Identifier`; enum'lar `TopLabel`, `DefectLabel`, `Split`, `AnnotationStatus`, `AssetType`, `Severity`, `Disposition`; `ErrorCode`, `AdaptError(code, message, details=None)` + `.to_dict()`, alt sınıflar `SplitViolation(message, details=None)`, `ArtifactMismatch(message, details=None)`, `IdempotencyConflict(message, details=None)`.

- [ ] **Step 1: Başarısız testi yaz** — `tests/unit/test_domain_base.py`:
```python
from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.enums import DefectLabel, Split, TopLabel
from adapt_vision.domain.errors import AdaptError, ErrorCode, SplitViolation


class _Probe(DomainModel):
    probe_id: Identifier
    at: UtcDatetime
    digest: Sha256


GOOD_SHA = "a" * 64


def test_aware_datetime_is_normalized_to_utc():
    istanbul = timezone(timedelta(hours=3))
    p = _Probe(probe_id="p1", at=datetime(2026, 11, 10, 12, 0, tzinfo=istanbul), digest=GOOD_SHA)
    assert p.at == datetime(2026, 11, 10, 9, 0, tzinfo=UTC)
    assert p.at.utcoffset() == timedelta(0)


def test_naive_datetime_is_rejected():
    with pytest.raises(ValidationError):
        _Probe(probe_id="p1", at=datetime(2026, 11, 10, 12, 0), digest=GOOD_SHA)


@pytest.mark.parametrize("bad", ["A" * 64, "a" * 63, "g" * 64, ""])
def test_sha256_requires_lowercase_hex_64(bad):
    with pytest.raises(ValidationError):
        _Probe(probe_id="p1", at=datetime.now(UTC), digest=bad)


@pytest.mark.parametrize("bad", ["", "_x", "a b", "a/b", "x" * 129])
def test_identifier_rejects_unsafe_values(bad):
    with pytest.raises(ValidationError):
        _Probe(probe_id=bad, at=datetime.now(UTC), digest=GOOD_SHA)


def test_domain_model_forbids_extra_fields_and_is_frozen():
    with pytest.raises(ValidationError):
        _Probe(probe_id="p1", at=datetime.now(UTC), digest=GOOD_SHA, extra=1)
    p = _Probe(probe_id="p1", at=datetime.now(UTC), digest=GOOD_SHA)
    with pytest.raises(ValidationError):
        p.probe_id = "p2"
    assert p.schema_version == "1.0"


def test_label_and_split_vocabularies_match_needs():
    assert {m.value for m in TopLabel} == {"normal", "anomaly", "unknown"}
    assert {m.value for m in DefectLabel} == {
        "crack", "corrosion", "deformation", "scratch", "other", "unknown_anomaly"
    }
    assert [m.value for m in Split] == ["train", "dev_search", "dev_confirm", "final_test"]


def test_error_codes_match_needs_section_17():
    assert {c.value for c in ErrorCode} == {
        "INVALID_SCHEMA", "QUALITY_BLOCKED", "SPLIT_VIOLATION", "BUDGET_EXCEEDED",
        "INSUFFICIENT_EVIDENCE", "TOOL_TIMEOUT", "ARTIFACT_MISMATCH", "IDEMPOTENCY_CONFLICT",
    }


def test_adapt_error_serializes_structured_payload():
    err = SplitViolation("final_test yasak", {"profile": "research"})
    assert isinstance(err, AdaptError)
    assert err.code is ErrorCode.SPLIT_VIOLATION
    assert err.to_dict() == {
        "code": "SPLIT_VIOLATION", "message": "final_test yasak", "details": {"profile": "research"}
    }
```

- [ ] **Step 2: Başarısız olduğunu gör**

Run: `uv run pytest tests/unit/test_domain_base.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'adapt_vision.domain'`

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/domain/base.py`:
```python
"""Tüm domain sözleşmelerinin ortak tabanı (needs §16)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, StringConstraints

SCHEMA_VERSION = "1.0"


def _to_utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


UtcDatetime = Annotated[AwareDatetime, AfterValidator(_to_utc)]
Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Identifier = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")]


class DomainModel(BaseModel):
    """Değişmez, ek alan kabul etmeyen, sürümlü sözleşme tabanı."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = SCHEMA_VERSION
```

`src/adapt_vision/domain/enums.py`:
```python
"""Kontrollü sözlükler (needs §5.2, §5.3)."""

from enum import StrEnum


class TopLabel(StrEnum):
    NORMAL = "normal"
    ANOMALY = "anomaly"
    UNKNOWN = "unknown"


class DefectLabel(StrEnum):
    CRACK = "crack"
    CORROSION = "corrosion"
    DEFORMATION = "deformation"
    SCRATCH = "scratch"
    OTHER = "other"
    UNKNOWN_ANOMALY = "unknown_anomaly"


class Split(StrEnum):
    TRAIN = "train"
    DEV_SEARCH = "dev_search"
    DEV_CONFIRM = "dev_confirm"
    FINAL_TEST = "final_test"


class AnnotationStatus(StrEnum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    DISPUTED = "disputed"
    WEAK = "weak"


class AssetType(StrEnum):
    IMAGE = "image"
    MASK = "mask"


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Disposition(StrEnum):
    FLAGGED = "flagged"
    QUARANTINED = "quarantined"
    ACCEPTED = "accepted"
```

`src/adapt_vision/domain/errors.py`:
```python
"""Yapılandırılmış hata kodları (needs §17)."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Any


class ErrorCode(StrEnum):
    INVALID_SCHEMA = "INVALID_SCHEMA"
    QUALITY_BLOCKED = "QUALITY_BLOCKED"
    SPLIT_VIOLATION = "SPLIT_VIOLATION"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    TOOL_TIMEOUT = "TOOL_TIMEOUT"
    ARTIFACT_MISMATCH = "ARTIFACT_MISMATCH"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"


class AdaptError(Exception):
    """Araçların döndürdüğü makine-okunur hata."""

    def __init__(
        self, code: ErrorCode, message: str, details: Mapping[str, Any] | None = None
    ) -> None:
        super().__init__(f"{code.value}: {message}")
        self.code = code
        self.message = message
        self.details = dict(details or {})

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code.value, "message": self.message, "details": self.details}


class SplitViolation(AdaptError):
    def __init__(self, message: str, details: Mapping[str, Any] | None = None) -> None:
        super().__init__(ErrorCode.SPLIT_VIOLATION, message, details)


class ArtifactMismatch(AdaptError):
    def __init__(self, message: str, details: Mapping[str, Any] | None = None) -> None:
        super().__init__(ErrorCode.ARTIFACT_MISMATCH, message, details)


class IdempotencyConflict(AdaptError):
    def __init__(self, message: str, details: Mapping[str, Any] | None = None) -> None:
        super().__init__(ErrorCode.IDEMPOTENCY_CONFLICT, message, details)
```

- [ ] **Step 4: Testlerin geçtiğini doğrula**

Run: `uv run pytest tests/unit/test_domain_base.py -v`
Expected: tümü PASS

- [ ] **Step 5: Commit**
```bash
git add src/adapt_vision/domain tests/unit/test_domain_base.py
git commit -m "feat(domain): temel tipler, sözlükler ve hata kodları (PB-02)"
```

---

### Task 3: Veri varlıkları ve JSON Schema sözleşmeleri (PB-03)

**Files:**
- Create: `src/adapt_vision/domain/data.py`, `src/adapt_vision/contracts.py`, `scripts/export_schemas.py`, `schemas/*.schema.json` (script üretir)
- Test: `tests/unit/test_domain_data.py`, `tests/contracts/test_schemas.py`

**Interfaces:**
- Consumes: Task 2 `DomainModel`, `UtcDatetime`, `Sha256`, `Identifier`, enum'lar.
- Produces: `Source`, `Asset`, `Annotation`, `QualityIssue`, `TransformRun`, `SplitAssignment`, `SplitVersion` (`assets_in(split: Split) -> tuple[str, ...]`, `split_of(asset_id: str) -> Split`, KeyError bilinmeyen varlıkta), `DatasetVersion`; `adapt_vision.contracts.EXPORTED_MODELS: dict[str, type[BaseModel]]`, `export_json_schemas(out_dir: Path) -> list[Path]`.

- [ ] **Step 1: Başarısız testi yaz** — `tests/unit/test_domain_data.py`:
```python
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.domain.data import (
    Annotation, Asset, DatasetVersion, Source, SplitAssignment, SplitVersion, TransformRun,
)
from adapt_vision.domain.enums import AnnotationStatus, AssetType, DefectLabel, Split, TopLabel

NOW = datetime(2026, 11, 10, tzinfo=UTC)
SHA = "0" * 64


def _asset(**kw):
    base = dict(
        id="img_00421", source_id="mvtec_ad", raw_uri="raw/bottle/000.png", sha256=SHA,
        mime="image/png", width=1024, height=1024, group_id="capture_group_021",
        asset_type=AssetType.IMAGE,
    )
    base.update(kw)
    return Asset(**base)


def _annotation(**kw):
    base = dict(
        id="ann_1", asset_id="img_00421", top_label=TopLabel.ANOMALY,
        defect_label=DefectLabel.CRACK, mask_available=True, mask_uri="gt/000_mask.png",
        mask_sha256=SHA, annotator="mvtec", guideline_version="mvtec_ad_official",
        status=AnnotationStatus.VERIFIED, label_source="dataset_official", created_at=NOW,
    )
    base.update(kw)
    return Annotation(**base)


def test_source_requires_license_and_aware_time():
    Source(id="mvtec_ad", uri="https://example.org/mvtec", acquisition_time=NOW,
           license_id="CC-BY-NC-SA-4.0", access_scope="public", source_version="1.0")
    with pytest.raises(ValidationError):
        Source(id="mvtec_ad", uri="u", acquisition_time=datetime(2026, 1, 1),
               license_id="x", access_scope="public", source_version="1")
    with pytest.raises(ValidationError):
        Source(id="mvtec_ad", uri="u", acquisition_time=NOW, license_id="",
               access_scope="public", source_version="1")


def test_asset_validates_hash_and_dimensions():
    assert _asset().equipment_id is None
    with pytest.raises(ValidationError):
        _asset(sha256="xyz")
    with pytest.raises(ValidationError):
        _asset(width=0)
    with pytest.raises(ValidationError):
        _asset(mime="application/pdf")


def test_missing_mask_is_not_a_normal_mask():
    ann = _annotation(mask_available=False, mask_uri=None, mask_sha256=None)
    assert ann.mask_available is False
    with pytest.raises(ValidationError, match="mask"):
        _annotation(mask_available=True, mask_uri=None, mask_sha256=None)
    with pytest.raises(ValidationError, match="mask"):
        _annotation(mask_available=False, mask_uri="gt/x.png", mask_sha256=SHA)


def test_defect_label_only_for_anomaly():
    _annotation(top_label=TopLabel.NORMAL, defect_label=None, mask_available=False,
                mask_uri=None, mask_sha256=None)
    with pytest.raises(ValidationError, match="defect_label"):
        _annotation(top_label=TopLabel.NORMAL, defect_label=DefectLabel.CRACK)


def _split(assignments):
    return SplitVersion(id="split_v1", dataset_version_id="ds_v1", seed=42, rules_hash=SHA,
                        assignments=tuple(assignments), locked_at=NOW)


def test_split_rejects_group_leakage_across_partitions():
    with pytest.raises(ValidationError, match="sızıntı"):
        _split([
            SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN),
            SplitAssignment(asset_id="a2", group_id="g1", split=Split.FINAL_TEST),
        ])


def test_split_rejects_duplicate_asset():
    with pytest.raises(ValidationError, match="birden fazla"):
        _split([
            SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN),
            SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN),
        ])


def test_split_queries():
    sv = _split([
        SplitAssignment(asset_id="a1", group_id="g1", split=Split.TRAIN),
        SplitAssignment(asset_id="a2", group_id="g1", split=Split.TRAIN),
        SplitAssignment(asset_id="a3", group_id="g2", split=Split.DEV_SEARCH),
    ])
    assert sv.assets_in(Split.TRAIN) == ("a1", "a2")
    assert sv.assets_in(Split.FINAL_TEST) == ()
    assert sv.split_of("a3") is Split.DEV_SEARCH
    with pytest.raises(KeyError):
        sv.split_of("missing")


def test_transform_run_and_dataset_version_require_lineage():
    TransformRun(id="tr_1", parent_asset_ids=("a1",), parameters={"size": 256},
                 code_hash="abc123", output_asset_ids=("a1_r256",), created_at=NOW)
    with pytest.raises(ValidationError):
        TransformRun(id="tr_1", parent_asset_ids=(), parameters={}, code_hash="abc",
                     output_asset_ids=("o",), created_at=NOW)
    DatasetVersion(id="ds_v1", manifest_uri="manifests/ds_v1.json", manifest_sha256=SHA,
                   license_summary=("CC-BY-NC-SA-4.0",))
    with pytest.raises(ValidationError):
        DatasetVersion(id="ds_v1", manifest_uri="m", manifest_sha256=SHA, license_summary=())
```

`tests/contracts/test_schemas.py`:
```python
import json
from pathlib import Path

import pytest

from adapt_vision.contracts import EXPORTED_MODELS, export_json_schemas

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas"


@pytest.mark.parametrize("name", sorted(EXPORTED_MODELS))
def test_committed_schema_matches_model(name):
    path = SCHEMA_DIR / f"{name}.schema.json"
    assert path.is_file(), f"{path} eksik: uv run python scripts/export_schemas.py"
    committed = json.loads(path.read_text(encoding="utf-8"))
    assert committed == EXPORTED_MODELS[name].model_json_schema(), (
        f"{name} sözleşmesi değişti; şemaları yeniden üretin"
    )


def test_every_schema_forbids_additional_properties():
    for name, model in EXPORTED_MODELS.items():
        assert model.model_json_schema().get("additionalProperties") is False, name


def test_export_writes_one_file_per_model(tmp_path):
    written = export_json_schemas(tmp_path)
    assert sorted(p.name for p in written) == sorted(f"{n}.schema.json" for n in EXPORTED_MODELS)
```

- [ ] **Step 2: Başarısız olduğunu gör**

Run: `uv run pytest tests/unit/test_domain_data.py tests/contracts -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'adapt_vision.domain.data'`

- [ ] **Step 3: Implementasyon** — `src/adapt_vision/domain/data.py`:
```python
"""Veri yönetimi varlıkları (needs §5.2, §5.3, §16.1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, PositiveInt, model_validator

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.enums import (
    AnnotationStatus, AssetType, DefectLabel, Disposition, Severity, Split, TopLabel,
)

ImageMime = Literal["image/png", "image/jpeg", "image/bmp", "image/tiff"]
AccessScope = Literal["public", "restricted", "confidential"]


class Source(DomainModel):
    id: Identifier
    uri: str = Field(min_length=1)
    acquisition_time: UtcDatetime
    license_id: str = Field(min_length=1)
    access_scope: AccessScope
    source_version: str = Field(min_length=1)


class Asset(DomainModel):
    id: Identifier
    source_id: Identifier
    raw_uri: str = Field(min_length=1)
    sha256: Sha256
    mime: ImageMime
    width: PositiveInt
    height: PositiveInt
    group_id: Identifier
    asset_type: AssetType
    equipment_id: str | None = None  # bilinmeyen fiziksel kimlik uydurulmaz


class Annotation(DomainModel):
    id: Identifier
    asset_id: Identifier
    top_label: TopLabel
    defect_label: DefectLabel | None = None
    mask_available: bool
    mask_uri: str | None = None
    mask_sha256: Sha256 | None = None
    annotator: str = Field(min_length=1)
    guideline_version: str = Field(min_length=1)
    status: AnnotationStatus
    label_source: str = Field(min_length=1)
    created_at: UtcDatetime

    @model_validator(mode="after")
    def _consistent(self) -> Annotation:
        has_ref = self.mask_uri is not None and self.mask_sha256 is not None
        partial = (self.mask_uri is None) != (self.mask_sha256 is None)
        if partial or self.mask_available != has_ref:
            raise ValueError("mask_available=true yalnız mask_uri ve mask_sha256 birlikte varsa")
        if self.top_label is not TopLabel.ANOMALY and self.defect_label is not None:
            raise ValueError("defect_label yalnız top_label=anomaly iken verilebilir")
        return self


class QualityIssue(DomainModel):
    id: Identifier
    asset_id: Identifier
    check_version: str = Field(min_length=1)
    issue_type: str = Field(min_length=1)
    severity: Severity
    measurement: float | None = None
    disposition: Disposition


class TransformRun(DomainModel):
    id: Identifier
    parent_asset_ids: tuple[Identifier, ...] = Field(min_length=1)
    parameters: dict[str, Any]
    code_hash: str = Field(min_length=1)
    output_asset_ids: tuple[Identifier, ...] = Field(min_length=1)
    created_at: UtcDatetime


class SplitAssignment(DomainModel):
    asset_id: Identifier
    group_id: Identifier
    split: Split


class SplitVersion(DomainModel):
    id: Identifier
    dataset_version_id: Identifier
    seed: int
    rules_hash: Sha256
    assignments: tuple[SplitAssignment, ...]
    locked_at: UtcDatetime | None = None

    @model_validator(mode="after")
    def _no_group_leakage(self) -> SplitVersion:
        seen: set[str] = set()
        group_split: dict[str, Split] = {}
        for a in self.assignments:
            if a.asset_id in seen:
                raise ValueError(f"varlık {a.asset_id} birden fazla kez atanmış")
            seen.add(a.asset_id)
            first = group_split.setdefault(a.group_id, a.split)
            if first is not a.split:
                raise ValueError(
                    f"grup {a.group_id} hem {first.value} hem {a.split.value} bölmesinde (sızıntı)"
                )
        return self

    def assets_in(self, split: Split) -> tuple[str, ...]:
        return tuple(a.asset_id for a in self.assignments if a.split is split)

    def split_of(self, asset_id: str) -> Split:
        for a in self.assignments:
            if a.asset_id == asset_id:
                return a.split
        raise KeyError(asset_id)


class DatasetVersion(DomainModel):
    id: Identifier
    manifest_uri: str = Field(min_length=1)
    manifest_sha256: Sha256
    parent_version: Identifier | None = None
    transform_ids: tuple[Identifier, ...] = ()
    license_summary: tuple[str, ...] = Field(min_length=1)
```

`src/adapt_vision/contracts.py`:
```python
"""Dışa aktarılan JSON Schema sözleşmeleri kaydı (DoD madde 4)."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from adapt_vision.domain.data import (
    Annotation, Asset, DatasetVersion, QualityIssue, Source, SplitVersion, TransformRun,
)

EXPORTED_MODELS: dict[str, type[BaseModel]] = {
    "source": Source,
    "asset": Asset,
    "annotation": Annotation,
    "quality_issue": QualityIssue,
    "transform_run": TransformRun,
    "split_version": SplitVersion,
    "dataset_version": DatasetVersion,
}


def export_json_schemas(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, model in sorted(EXPORTED_MODELS.items()):
        path = out_dir / f"{name}.schema.json"
        text = json.dumps(model.model_json_schema(), indent=2, sort_keys=True, ensure_ascii=False)
        path.write_text(text + "\n", encoding="utf-8", newline="\n")
        written.append(path)
    return written
```

`scripts/export_schemas.py`:
```python
"""schemas/ dizinindeki JSON Schema dosyalarını yeniden üretir."""

from pathlib import Path

from adapt_vision.contracts import export_json_schemas

if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "schemas"
    for path in export_json_schemas(out):
        print(path.relative_to(out.parent))
```

- [ ] **Step 4: Şemaları üret ve testleri çalıştır**

Run: `uv run python scripts/export_schemas.py` ardından `uv run pytest tests/unit/test_domain_data.py tests/contracts -v`
Expected: tümü PASS (7 şema dosyası yazıldı)

- [ ] **Step 5: Commit**
```bash
git add src/adapt_vision/domain/data.py src/adapt_vision/contracts.py scripts schemas tests
git commit -m "feat(domain): veri varlıkları ve JSON Schema sözleşmeleri (PB-03)"
```

---

### Task 4: İçerik hash'leme ve atomik manifest (PB-04)

**Files:**
- Create: `src/adapt_vision/storage/__init__.py` (boş), `src/adapt_vision/storage/hashing.py`, `src/adapt_vision/storage/manifest.py`
- Test: `tests/unit/test_hashing.py`, `tests/unit/test_manifest.py`

**Interfaces:**
- Consumes: Task 2 `DomainModel`, `Identifier`, `Sha256`, `UtcDatetime`, `ArtifactMismatch`, `IdempotencyConflict`.
- Produces: `sha256_bytes(data: bytes) -> str`, `sha256_file(path: Path) -> str`, `canonical_json(obj) -> bytes`, `sha256_json(obj) -> str`, `content_id(prefix: str, *parts: str) -> str`; `ManifestEntry(path, sha256, size_bytes)`, `Manifest(manifest_id, created_at, entries, metadata)`, `build_manifest(manifest_id, root, relative_paths, metadata=None, now=None) -> Manifest`, `manifest_bytes(m) -> bytes`, `write_manifest_atomic(m, path) -> str` (dosya sha256'sı), `read_manifest(path, expected_sha256=None) -> Manifest`, `verify_manifest_files(m, root) -> list[str]` (`"missing:<path>"` / `"mismatch:<path>"`).

- [ ] **Step 1: Başarısız testleri yaz**

`tests/unit/test_hashing.py`:
```python
import pytest

from adapt_vision.storage.hashing import (
    canonical_json, content_id, sha256_bytes, sha256_file, sha256_json,
)


def test_sha256_known_vectors():
    assert sha256_bytes(b"") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    assert sha256_bytes(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_sha256_file_matches_bytes(tmp_path):
    data = bytes(range(256)) * 5000  # birden fazla okuma parçası
    f = tmp_path / "x.bin"
    f.write_bytes(data)
    assert sha256_file(f) == sha256_bytes(data)


def test_canonical_json_is_order_independent_and_strict():
    assert canonical_json({"b": 1, "a": [1, 2]}) == canonical_json({"a": [1, 2], "b": 1})
    assert sha256_json({"b": 1, "a": 2}) == sha256_json({"a": 2, "b": 1})
    with pytest.raises(ValueError):
        canonical_json({"x": float("nan")})


def test_content_id_is_deterministic_and_unambiguous():
    assert content_id("asset", "src", "abc") == content_id("asset", "src", "abc")
    assert content_id("asset", "a", "bc") != content_id("asset", "ab", "c")
    cid = content_id("asset", "x")
    assert cid.startswith("asset_") and len(cid) == len("asset_") + 16
    with pytest.raises(ValueError):
        content_id("bad prefix", "x")
```

`tests/unit/test_manifest.py`:
```python
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.domain.errors import ArtifactMismatch, IdempotencyConflict
from adapt_vision.storage.hashing import sha256_bytes
from adapt_vision.storage.manifest import (
    ManifestEntry, build_manifest, manifest_bytes, read_manifest, verify_manifest_files,
    write_manifest_atomic,
)

NOW = datetime(2026, 11, 10, tzinfo=UTC)


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "root"
    (root / "a").mkdir(parents=True)
    (root / "a" / "1.png").write_bytes(b"one")
    (root / "2.png").write_bytes(b"two")
    return root


def test_build_manifest_hashes_sorted_entries(tree):
    m = build_manifest("ds_v1", tree, ["2.png", "a/1.png", "2.png"], {"k": "v"}, now=NOW)
    assert [e.path for e in m.entries] == ["2.png", "a/1.png"]
    assert m.entries[1].sha256 == sha256_bytes(b"one")
    assert m.entries[1].size_bytes == 3


@pytest.mark.parametrize("bad", ["/abs.png", "../up.png", "a\\b.png", "C:/x.png", "", "."])
def test_entry_path_must_be_relative_posix(bad):
    with pytest.raises(ValidationError):
        ManifestEntry(path=bad, sha256="0" * 64, size_bytes=0)


def test_write_is_atomic_idempotent_and_conflict_safe(tree, tmp_path):
    m = build_manifest("ds_v1", tree, ["2.png"], now=NOW)
    out = tmp_path / "manifests" / "ds_v1.json"
    digest = write_manifest_atomic(m, out)
    assert digest == sha256_bytes(out.read_bytes()) == sha256_bytes(manifest_bytes(m))
    assert write_manifest_atomic(m, out) == digest  # aynı içerik: no-op
    assert list(out.parent.glob("*.tmp")) == []
    other = build_manifest("ds_v1", tree, ["a/1.png"], now=NOW)
    with pytest.raises(IdempotencyConflict):
        write_manifest_atomic(other, out)


def test_read_verifies_expected_hash(tree, tmp_path):
    m = build_manifest("ds_v1", tree, ["2.png"], now=NOW)
    out = tmp_path / "m.json"
    digest = write_manifest_atomic(m, out)
    assert read_manifest(out, expected_sha256=digest) == m
    with pytest.raises(ArtifactMismatch):
        read_manifest(out, expected_sha256="f" * 64)


def test_verify_detects_missing_and_modified_files(tree):
    m = build_manifest("ds_v1", tree, ["2.png", "a/1.png"], now=NOW)
    assert verify_manifest_files(m, tree) == []
    (tree / "2.png").write_bytes(b"TWO")  # aynı boyut, farklı içerik
    (tree / "a" / "1.png").unlink()
    assert verify_manifest_files(m, tree) == ["mismatch:2.png", "missing:a/1.png"]
```

- [ ] **Step 2: Başarısız olduğunu gör**

Run: `uv run pytest tests/unit/test_hashing.py tests/unit/test_manifest.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'adapt_vision.storage'`

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/storage/hashing.py`:
```python
"""İçerik hash'leme yardımcıları (needs §6.2, NFR-01)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

_CHUNK_BYTES = 1 << 20
_ID_SEPARATOR = "\x1f"  # parça sınırlarını belirsizleştirmemek için ayırıcı


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_json(obj: Any) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_json(obj: Any) -> str:
    return sha256_bytes(canonical_json(obj))


def content_id(prefix: str, *parts: str) -> str:
    if not prefix.isidentifier():
        raise ValueError(f"geçersiz kimlik öneki: {prefix!r}")
    digest = sha256_bytes(_ID_SEPARATOR.join(parts).encode("utf-8"))
    return f"{prefix}_{digest[:16]}"
```

`src/adapt_vision/storage/manifest.py`:
```python
"""Atomik, hash doğrulamalı manifestler (needs §6.1 'Yayın', §6.2)."""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

from pydantic import Field, NonNegativeInt, field_validator, model_validator

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.errors import ArtifactMismatch, IdempotencyConflict
from adapt_vision.storage.hashing import sha256_bytes, sha256_file


class ManifestEntry(DomainModel):
    path: str
    sha256: Sha256
    size_bytes: NonNegativeInt

    @field_validator("path")
    @classmethod
    def _relative_posix(cls, value: str) -> str:
        p = PurePosixPath(value)
        if (
            value in ("", ".")
            or "\\" in value
            or ":" in value
            or p.is_absolute()
            or ".." in p.parts
        ):
            raise ValueError(f"manifest yolu göreli POSIX olmalı: {value!r}")
        return value


class Manifest(DomainModel):
    manifest_id: Identifier
    created_at: UtcDatetime
    entries: tuple[ManifestEntry, ...]
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _unique_paths(self) -> Manifest:
        paths = [e.path for e in self.entries]
        if len(paths) != len(set(paths)):
            raise ValueError("manifestte yinelenen yol var")
        return self


def build_manifest(
    manifest_id: str,
    root: Path,
    relative_paths: Iterable[str],
    metadata: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> Manifest:
    entries = []
    for rel in sorted(set(relative_paths)):
        file = root / PurePosixPath(rel)
        entries.append(
            ManifestEntry(path=rel, sha256=sha256_file(file), size_bytes=file.stat().st_size)
        )
    return Manifest(
        manifest_id=manifest_id,
        created_at=now or datetime.now(UTC),
        entries=tuple(entries),
        metadata=dict(metadata or {}),
    )


def manifest_bytes(manifest: Manifest) -> bytes:
    text = json.dumps(manifest.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False)
    return (text + "\n").encode("utf-8")


def write_manifest_atomic(manifest: Manifest, path: Path) -> str:
    """Manifesti atomik yazar; aynı içerik no-op, farklı içerik çakışmadır."""
    data = manifest_bytes(manifest)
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


def read_manifest(path: Path, expected_sha256: str | None = None) -> Manifest:
    data = path.read_bytes()
    actual = sha256_bytes(data)
    if expected_sha256 is not None and actual != expected_sha256:
        raise ArtifactMismatch(
            f"{path.name} hash'i beklenenle uyuşmuyor",
            {"path": str(path), "expected": expected_sha256, "actual": actual},
        )
    return Manifest.model_validate_json(data)


def verify_manifest_files(manifest: Manifest, root: Path) -> list[str]:
    """Manifest hash'i yetmez; referans verilen dosyaların kendisi de doğrulanır (§6.2)."""
    problems = []
    for entry in manifest.entries:
        file = root / PurePosixPath(entry.path)
        if not file.is_file():
            problems.append(f"missing:{entry.path}")
        elif file.stat().st_size != entry.size_bytes or sha256_file(file) != entry.sha256:
            problems.append(f"mismatch:{entry.path}")
    return problems
```

- [ ] **Step 4: Testlerin geçtiğini doğrula**

Run: `uv run pytest tests/unit/test_hashing.py tests/unit/test_manifest.py -v`
Expected: tümü PASS

- [ ] **Step 5: Commit**
```bash
git add src/adapt_vision/storage tests/unit/test_hashing.py tests/unit/test_manifest.py
git commit -m "feat(storage): içerik hash'leme ve atomik manifest (PB-04)"
```

---

### Task 5: Append-only olay günlüğü ve SQLite metadata deposu (PB-05)

**Files:**
- Create: `src/adapt_vision/storage/events.py`, `src/adapt_vision/storage/metadata.py`
- Test: `tests/unit/test_events.py`, `tests/unit/test_metadata_store.py`

**Interfaces:**
- Consumes: Task 2 tipleri/hatalar, Task 3 `Source`, `Asset`, Task 4 `canonical_json`.
- Produces: `Event` (event_id, event_type, occurred_at, trace_id, entity_id, payload_ref, attributes), `make_event(event_type, trace_id, entity_id, *, payload_ref=None, attributes=None, now=None) -> Event`, `EventLog(path)` + `.append(event) -> None`, `.read_all() -> list[Event]`; `MetadataStore(db_path)` (context manager) + `put_source(Source) -> bool`, `get_source(id) -> Source | None`, `put_asset(Asset) -> bool`, `get_asset(id) -> Asset | None`, `assets_with_sha256(sha) -> list[Asset]`. `put_*` yeni kayıtta `True`, birebir aynı kayıtta `False`, farklı içerikte `IdempotencyConflict`.

- [ ] **Step 1: Başarısız testleri yaz**

`tests/unit/test_events.py`:
```python
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from adapt_vision.storage.events import EventLog, make_event

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_append_and_read_roundtrip(tmp_path):
    log = EventLog(tmp_path / "events.jsonl")
    e1 = make_event("data.ingested", "trace_1", "asset_1", attributes={"n": 3}, now=NOW)
    e2 = make_event("data.quarantined", "trace_1", "asset_2", payload_ref="q/1.json", now=NOW)
    log.append(e1)
    log.append(e2)
    assert log.read_all() == [e1, e2]
    assert e1.event_id != e2.event_id


def test_missing_log_reads_empty(tmp_path):
    assert EventLog(tmp_path / "none.jsonl").read_all() == []


def test_torn_final_line_is_ignored_but_mid_file_corruption_fails(tmp_path):
    path = tmp_path / "events.jsonl"
    log = EventLog(path)
    e1 = make_event("a.b", "t", "x", now=NOW)
    log.append(e1)
    with path.open("a", encoding="utf-8") as fh:
        fh.write('{"event_id": "evt_torn"')  # çökme sırasında yarım kalan yazım
    assert log.read_all() == [e1]
    path.write_text('{"broken": true}\n' + path.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(ValidationError):
        log.read_all()


def test_event_type_must_be_dotted_lowercase():
    with pytest.raises(ValidationError):
        make_event("Data Ingested", "t", "x", now=NOW)
```

`tests/unit/test_metadata_store.py`:
```python
import sqlite3
from datetime import UTC, datetime

import pytest

from adapt_vision.domain.data import Asset, Source
from adapt_vision.domain.enums import AssetType
from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.metadata import MetadataStore

NOW = datetime(2026, 11, 10, tzinfo=UTC)
SRC = Source(id="mvtec_ad", uri="https://example.org", acquisition_time=NOW,
             license_id="CC-BY-NC-SA-4.0", access_scope="public", source_version="1.0")


def _asset(asset_id="img_1", sha="1" * 64, source_id="mvtec_ad"):
    return Asset(id=asset_id, source_id=source_id, raw_uri=f"raw/{asset_id}.png", sha256=sha,
                 mime="image/png", width=8, height=8, group_id="g1", asset_type=AssetType.IMAGE)


@pytest.fixture
def store(tmp_path):
    with MetadataStore(tmp_path / "meta.sqlite") as s:
        yield s


def test_put_is_idempotent(store):
    assert store.put_source(SRC) is True
    assert store.put_source(SRC) is False
    assert store.get_source("mvtec_ad") == SRC
    assert store.get_source("nope") is None


def test_conflicting_payload_for_same_id_is_rejected(store):
    store.put_source(SRC)
    changed = SRC.model_copy(update={"license_id": "other"})
    with pytest.raises(IdempotencyConflict):
        store.put_source(changed)


def test_assets_require_existing_source_and_are_queryable_by_hash(store):
    with pytest.raises(sqlite3.IntegrityError):
        store.put_asset(_asset(source_id="unknown_src"))
    store.put_source(SRC)
    a1, a2 = _asset("img_1"), _asset("img_2")
    assert store.put_asset(a1) and store.put_asset(a2)
    assert store.get_asset("img_1") == a1
    assert [a.id for a in store.assets_with_sha256("1" * 64)] == ["img_1", "img_2"]


def test_data_persists_across_connections(tmp_path):
    db = tmp_path / "meta.sqlite"
    with MetadataStore(db) as s:
        s.put_source(SRC)
    with MetadataStore(db) as s:
        assert s.get_source("mvtec_ad") == SRC
```

- [ ] **Step 2: Başarısız olduğunu gör**

Run: `uv run pytest tests/unit/test_events.py tests/unit/test_metadata_store.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'adapt_vision.storage.events'`

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/storage/events.py`:
```python
"""Append-only JSONL olay günlüğü (needs §17 olay zarfı, NFR-04)."""

from __future__ import annotations

import json
import os
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from pydantic import Field, StringConstraints

from adapt_vision.domain.base import DomainModel, Identifier, UtcDatetime

EventType = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)*$")]
AttributeValue = str | int | float | bool | None


class Event(DomainModel):
    event_id: Identifier
    event_type: EventType
    occurred_at: UtcDatetime
    trace_id: Identifier
    entity_id: Identifier
    payload_ref: str | None = None
    attributes: dict[str, AttributeValue] = Field(default_factory=dict)


def make_event(
    event_type: str,
    trace_id: str,
    entity_id: str,
    *,
    payload_ref: str | None = None,
    attributes: Mapping[str, AttributeValue] | None = None,
    now: datetime | None = None,
) -> Event:
    return Event(
        event_id=f"evt_{uuid.uuid4().hex}",
        event_type=event_type,
        occurred_at=now or datetime.now(UTC),
        trace_id=trace_id,
        entity_id=entity_id,
        payload_ref=payload_ref,
        attributes=dict(attributes or {}),
    )


class EventLog:
    """Yalnız ekleme yapılan günlük; ham görüntü veya gizli pasaj yazılmaz (needs §17)."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def append(self, event: Event) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        with self._path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def read_all(self) -> list[Event]:
        if not self._path.exists():
            return []
        lines = self._path.read_text(encoding="utf-8").split("\n")
        # Son eleman: dosya '\n' ile bittiyse boş, bitmediyse çökmeyle yarım kalmış yazım.
        complete = lines[:-1]
        return [Event.model_validate_json(line) for line in complete if line.strip()]
```

`src/adapt_vision/storage/metadata.py`:
```python
"""SQLite metadata deposu (ADR-006). Görüntü baytları burada tutulmaz (needs §6.1)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from types import TracebackType
from typing import TypeVar

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.data import Asset, Source
from adapt_vision.domain.errors import IdempotencyConflict
from adapt_vision.storage.hashing import canonical_json

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(id),
    sha256 TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_assets_sha256 ON assets(sha256);
"""

M = TypeVar("M", bound=DomainModel)


class MetadataStore:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path)
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> MetadataStore:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def put_source(self, source: Source) -> bool:
        return self._put("sources", source.id, source, {})

    def get_source(self, source_id: str) -> Source | None:
        return self._get("sources", source_id, Source)

    def put_asset(self, asset: Asset) -> bool:
        return self._put(
            "assets", asset.id, asset, {"source_id": asset.source_id, "sha256": asset.sha256}
        )

    def get_asset(self, asset_id: str) -> Asset | None:
        return self._get("assets", asset_id, Asset)

    def assets_with_sha256(self, sha256: str) -> list[Asset]:
        rows = self._conn.execute(
            "SELECT body FROM assets WHERE sha256 = ? ORDER BY id", (sha256,)
        ).fetchall()
        return [Asset.model_validate_json(row[0]) for row in rows]

    def _put(self, table: str, row_id: str, model: DomainModel, extra: dict[str, str]) -> bool:
        body = canonical_json(model.model_dump(mode="json")).decode("utf-8")
        row = self._conn.execute(f"SELECT body FROM {table} WHERE id = ?", (row_id,)).fetchone()
        if row is not None:
            if row[0] == body:
                return False
            raise IdempotencyConflict(
                f"{table}.{row_id} farklı içerikle zaten kayıtlı", {"table": table, "id": row_id}
            )
        columns = ["id", *extra, "body"]
        placeholders = ", ".join("?" * len(columns))
        with self._conn:
            self._conn.execute(
                f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
                [row_id, *extra.values(), body],
            )
        return True

    def _get(self, table: str, row_id: str, model_type: type[M]) -> M | None:
        row = self._conn.execute(f"SELECT body FROM {table} WHERE id = ?", (row_id,)).fetchone()
        return None if row is None else model_type.model_validate_json(row[0])
```

- [ ] **Step 4: Testlerin geçtiğini doğrula**

Run: `uv run pytest tests/unit/test_events.py tests/unit/test_metadata_store.py -v`
Expected: tümü PASS

- [ ] **Step 5: Commit**
```bash
git add src/adapt_vision/storage tests/unit/test_events.py tests/unit/test_metadata_store.py
git commit -m "feat(storage): append-only olay günlüğü ve idempotent metadata deposu (PB-05)"
```

---

### Task 6: SplitGuard ve modül import sınırı (PB-06)

**Files:**
- Create: `src/adapt_vision/data/__init__.py` (boş), `src/adapt_vision/data/split_guard.py`
- Test: `tests/leakage/test_split_guard.py`, `tests/leakage/test_import_boundaries.py`

**Interfaces:**
- Consumes: Task 3 `SplitVersion`, `Split`; Task 2 `SplitViolation`.
- Produces: `AccessProfile` (`RESEARCH`, `EVALUATOR`), `SplitGuard(split_version, profile)` + `.check(split) -> None`, `.assets_for(split) -> tuple[str, ...]`, `.split_of(asset_id) -> Split`, `.require_allowed(asset_ids: Iterable[str]) -> None`. Sonraki sprintlerdeki tüm veri okuyucular bu sınıftan geçer.

- [ ] **Step 1: Başarısız testleri yaz**

`tests/leakage/test_split_guard.py`:
```python
from datetime import UTC, datetime

import pytest

from adapt_vision.data.split_guard import AccessProfile, SplitGuard
from adapt_vision.domain.data import SplitAssignment, SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import ErrorCode, SplitViolation

SV = SplitVersion(
    id="split_v1", dataset_version_id="ds_v1", seed=42, rules_hash="0" * 64,
    locked_at=datetime(2026, 11, 10, tzinfo=UTC),
    assignments=(
        SplitAssignment(asset_id="tr1", group_id="g1", split=Split.TRAIN),
        SplitAssignment(asset_id="dv1", group_id="g2", split=Split.DEV_SEARCH),
        SplitAssignment(asset_id="ft1", group_id="g3", split=Split.FINAL_TEST),
    ),
)


@pytest.fixture
def research():
    return SplitGuard(SV, AccessProfile.RESEARCH)


@pytest.mark.parametrize("split", [Split.TRAIN, Split.DEV_SEARCH, Split.DEV_CONFIRM])
def test_research_profile_reads_development_splits(research, split):
    research.check(split)


def test_research_profile_cannot_list_final_test(research):
    """FR-14: araştırma süreci final test örneklerini göremez."""
    with pytest.raises(SplitViolation) as exc:
        research.assets_for(Split.FINAL_TEST)
    assert exc.value.code is ErrorCode.SPLIT_VIOLATION


def test_research_profile_cannot_resolve_final_asset(research):
    with pytest.raises(SplitViolation):
        research.split_of("ft1")
    with pytest.raises(SplitViolation):
        research.require_allowed(["tr1", "ft1"])


def test_string_split_value_is_also_guarded(research):
    with pytest.raises(SplitViolation):
        research.check("final_test")


def test_evaluator_profile_reads_final_test():
    guard = SplitGuard(SV, AccessProfile.EVALUATOR)
    assert guard.assets_for(Split.FINAL_TEST) == ("ft1",)
    assert guard.split_of("ft1") is Split.FINAL_TEST
```

`tests/leakage/test_import_boundaries.py`:
```python
"""Final değerlendiriciye yalnız evaluation paketi erişebilir (spec §2, AC-14)."""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "adapt_vision"
FORBIDDEN = "adapt_vision.evaluation.final"


def imported_modules(source: str, package: list[str]) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package[: len(package) - (node.level - 1)]
                module = ".".join(base + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            names.add(module)
            names.update(f"{module}.{alias.name}" for alias in node.names)
    return names


def _package_of(py: Path) -> list[str]:
    rel = py.relative_to(SRC)
    return ["adapt_vision", *rel.parts[:-1]]


def _is_forbidden(name: str) -> bool:
    return name == FORBIDDEN or name.startswith(FORBIDDEN + ".")


def test_only_evaluation_package_imports_final_evaluator():
    offenders = []
    for py in SRC.rglob("*.py"):
        if py.relative_to(SRC).parts[0] == "evaluation":
            continue
        names = imported_modules(py.read_text(encoding="utf-8"), _package_of(py))
        offenders += [f"{py.relative_to(SRC)} -> {n}" for n in names if _is_forbidden(n)]
    assert offenders == []


def test_scanner_detects_absolute_and_relative_forms():
    pkg = ["adapt_vision", "agents"]
    assert any(map(_is_forbidden, imported_modules(
        "from adapt_vision.evaluation.final import run", pkg)))
    assert any(map(_is_forbidden, imported_modules("from adapt_vision.evaluation import final", pkg)))
    assert any(map(_is_forbidden, imported_modules("from ..evaluation import final", pkg)))
    assert any(map(_is_forbidden, imported_modules("import adapt_vision.evaluation.final", pkg)))
    assert not any(map(_is_forbidden, imported_modules("from ..evaluation import metrics", pkg)))
```

- [ ] **Step 2: Başarısız olduğunu gör**

Run: `uv run pytest tests/leakage -v`
Expected: `test_split_guard.py` FAIL — `ModuleNotFoundError: No module named 'adapt_vision.data'`; `test_import_boundaries.py` PASS (henüz ihlal yok, tarayıcı öz-testi geçer)

- [ ] **Step 3: Implementasyon** — `src/adapt_vision/data/split_guard.py`:
```python
"""Final test erişim kapısı (FR-14, needs §5.3, §12.4).

Araştırma sürecindeki her veri okuma bu kapıdan geçer. Final test örnekleri,
etiketleri ve hatta üyelik bilgisi yalnız evaluator profiline açıktır.
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum

from adapt_vision.domain.data import SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import SplitViolation


class AccessProfile(StrEnum):
    RESEARCH = "research"
    EVALUATOR = "evaluator"


class SplitGuard:
    def __init__(self, split_version: SplitVersion, profile: AccessProfile) -> None:
        self._split_version = split_version
        self._profile = profile

    @property
    def profile(self) -> AccessProfile:
        return self._profile

    def check(self, split: Split | str) -> None:
        if Split(split) is Split.FINAL_TEST and self._profile is not AccessProfile.EVALUATOR:
            raise SplitViolation(
                "final_test yalnız evaluator profiline açık",
                {"profile": self._profile.value, "split_version": self._split_version.id},
            )

    def assets_for(self, split: Split) -> tuple[str, ...]:
        self.check(split)
        return self._split_version.assets_in(Split(split))

    def split_of(self, asset_id: str) -> Split:
        split = self._split_version.split_of(asset_id)
        self.check(split)
        return split

    def require_allowed(self, asset_ids: Iterable[str]) -> None:
        for asset_id in asset_ids:
            self.split_of(asset_id)
```

- [ ] **Step 4: Testlerin geçtiğini doğrula**

Run: `uv run pytest tests/leakage -v`
Expected: tümü PASS

- [ ] **Step 5: Commit**
```bash
git add src/adapt_vision/data tests/leakage
git commit -m "feat(data): final test erişim kapısı ve import sınırı testi (PB-06)"
```

---

### Task 7: MVTec AD kapsam tarayıcısı ve CLI (PB-07)

**Files:**
- Create: `src/adapt_vision/data/mvtec_scan.py`, `src/adapt_vision/interfaces/__init__.py` (boş), `src/adapt_vision/interfaces/cli.py`, `tests/fixtures/__init__.py` (boş), `tests/fixtures/synthetic.py`, `tests/conftest.py`
- Test: `tests/unit/test_mvtec_scan.py`, `tests/integration/test_cli.py`

**Interfaces:**
- Consumes: Task 2 `DomainModel`, `DefectLabel`.
- Produces: `DefectTypeStats(name, n_images, n_masks, ontology_candidate)`, `CategoryStats(category, n_train_good, n_test_good, defect_types, image_size)` + `.n_test_anomalous`, `.mask_coverage`; `suggest_ontology(defect_name: str) -> DefectLabel`, `scan_category(cat_dir: Path) -> CategoryStats`, `scan_mvtec(root: Path) -> list[CategoryStats]` (kategori yoksa `FileNotFoundError`), `coverage_table(stats) -> pandas.DataFrame`, `coverage_markdown(stats) -> str`; CLI `adapt scan-mvtec ROOT [--out PATH]`. Test yardımcısı `tests.fixtures.synthetic.write_png(path, size=(16, 16), value=128)` ve `make_mvtec_tree(root) -> Path`; pytest fixture `mvtec_root`.

- [ ] **Step 1: Sentetik fixture üreticisini yaz**

`tests/fixtures/synthetic.py`:
```python
"""Lisans sorunu olmayan küçük sentetik görüntü fixture'ları."""

from pathlib import Path

import numpy as np
from PIL import Image


def write_png(path: Path, size: tuple[int, int] = (16, 16), value: int = 128) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.full((size[1], size[0]), value, dtype=np.uint8)).save(path)
    return path


def make_mvtec_tree(root: Path) -> Path:
    """MVTec AD dizin düzenini taklit eden minik ağaç."""
    for i in range(3):
        write_png(root / "bottle" / "train" / "good" / f"{i:03d}.png", size=(20, 10))
    for i in range(2):
        write_png(root / "bottle" / "test" / "good" / f"{i:03d}.png", size=(20, 10))
        write_png(root / "bottle" / "test" / "broken_large" / f"{i:03d}.png", size=(20, 10))
        write_png(root / "bottle" / "ground_truth" / "broken_large" / f"{i:03d}_mask.png")
    write_png(root / "bottle" / "test" / "crack" / "000.png", size=(20, 10))  # maskesiz
    for i in range(2):
        write_png(root / "metal_nut" / "train" / "good" / f"{i:03d}.png")
        write_png(root / "metal_nut" / "test" / "bent" / f"{i:03d}.png")
    write_png(root / "metal_nut" / "ground_truth" / "bent" / "000_mask.png")
    (root / "license").mkdir()
    (root / "license" / "LICENSE.txt").write_text("license text", encoding="utf-8")
    (root / "readme.txt").write_text("not a category", encoding="utf-8")
    return root
```

`tests/conftest.py`:
```python
import pytest

from tests.fixtures.synthetic import make_mvtec_tree


@pytest.fixture
def mvtec_root(tmp_path):
    return make_mvtec_tree(tmp_path / "mvtec")
```

Ayrıca `tests/__init__.py` (boş) oluştur ki `tests.fixtures` import edilebilsin.

- [ ] **Step 2: Başarısız testleri yaz**

`tests/unit/test_mvtec_scan.py`:
```python
import pytest

from adapt_vision.data.mvtec_scan import (
    coverage_markdown, coverage_table, scan_mvtec, suggest_ontology,
)
from adapt_vision.domain.enums import DefectLabel


def test_scan_counts_images_defects_and_masks(mvtec_root):
    stats = {s.category: s for s in scan_mvtec(mvtec_root)}
    assert sorted(stats) == ["bottle", "metal_nut"]  # 'license' kategori değil
    bottle = stats["bottle"]
    assert (bottle.n_train_good, bottle.n_test_good, bottle.n_test_anomalous) == (3, 2, 3)
    defects = {d.name: d for d in bottle.defect_types}
    assert (defects["broken_large"].n_images, defects["broken_large"].n_masks) == (2, 2)
    assert (defects["crack"].n_images, defects["crack"].n_masks) == (1, 0)
    assert bottle.mask_coverage == pytest.approx(2 / 3)
    assert bottle.image_size == (20, 10)
    assert stats["metal_nut"].mask_coverage == pytest.approx(0.5)


def test_ontology_is_only_a_keyword_candidate():
    assert suggest_ontology("crack") is DefectLabel.CRACK
    assert suggest_ontology("Bent_Lead") is DefectLabel.DEFORMATION
    assert suggest_ontology("scratch_neck") is DefectLabel.SCRATCH
    assert suggest_ontology("color") is DefectLabel.UNKNOWN_ANOMALY  # korozyon varsayılmaz


def test_scan_rejects_root_without_categories(tmp_path):
    with pytest.raises(FileNotFoundError):
        scan_mvtec(tmp_path)


def test_coverage_table_and_markdown(mvtec_root):
    stats = scan_mvtec(mvtec_root)
    table = coverage_table(stats)
    assert list(table["category"]) == ["bottle", "metal_nut"]
    assert table.loc[0, "ontology_candidates"] == "crack"
    md = coverage_markdown(stats)
    assert md.splitlines()[0].startswith("| category |")
    assert "| bottle |" in md and "doğrulanmamış" in md
```

`tests/integration/test_cli.py`:
```python
from typer.testing import CliRunner

from adapt_vision.interfaces.cli import app

runner = CliRunner()


def test_scan_mvtec_writes_report(mvtec_root, tmp_path):
    out = tmp_path / "reports" / "coverage.md"
    result = runner.invoke(app, ["scan-mvtec", str(mvtec_root), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "| bottle |" in out.read_text(encoding="utf-8")


def test_scan_mvtec_reports_missing_root(tmp_path):
    result = runner.invoke(app, ["scan-mvtec", str(tmp_path / "missing")])
    assert result.exit_code != 0
```

- [ ] **Step 3: Başarısız olduğunu gör**

Run: `uv run pytest tests/unit/test_mvtec_scan.py tests/integration -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'adapt_vision.data.mvtec_scan'`

- [ ] **Step 4: Implementasyon**

`src/adapt_vision/data/mvtec_scan.py`:
```python
"""MVTec AD dizin tarayıcısı: kategori ve kusur kapsamı raporu (needs §5.1, §12.2).

Kategori seçimi sonuç görülmeden, yalnız örnek ve maske yeterliliğiyle yapılır.
Ontoloji eşleşmesi anahtar kelime ADAYIDIR; semantik etiket doğrulaması değildir.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from PIL import Image
from pydantic import NonNegativeInt

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.enums import DefectLabel

IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"})
ONTOLOGY_KEYWORDS: tuple[tuple[str, DefectLabel], ...] = (
    ("crack", DefectLabel.CRACK),
    ("scratch", DefectLabel.SCRATCH),
    ("bent", DefectLabel.DEFORMATION),
    ("squeeze", DefectLabel.DEFORMATION),
    ("fold", DefectLabel.DEFORMATION),
    ("rust", DefectLabel.CORROSION),
    ("corros", DefectLabel.CORROSION),
    ("oxid", DefectLabel.CORROSION),
)


class DefectTypeStats(DomainModel):
    name: str
    n_images: NonNegativeInt
    n_masks: NonNegativeInt
    ontology_candidate: DefectLabel


class CategoryStats(DomainModel):
    category: str
    n_train_good: NonNegativeInt
    n_test_good: NonNegativeInt
    defect_types: tuple[DefectTypeStats, ...]
    image_size: tuple[int, int] | None

    @property
    def n_test_anomalous(self) -> int:
        return sum(d.n_images for d in self.defect_types)

    @property
    def mask_coverage(self) -> float:
        total = self.n_test_anomalous
        return sum(d.n_masks for d in self.defect_types) / total if total else 0.0


def suggest_ontology(defect_name: str) -> DefectLabel:
    lowered = defect_name.lower()
    for keyword, label in ONTOLOGY_KEYWORDS:
        if keyword in lowered:
            return label
    return DefectLabel.UNKNOWN_ANOMALY


def _images(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)


def scan_category(cat_dir: Path) -> CategoryStats:
    train_good = _images(cat_dir / "train" / "good")
    test_dir = cat_dir / "test"
    test_good = _images(test_dir / "good")
    defect_dirs = (
        sorted(p for p in test_dir.iterdir() if p.is_dir() and p.name != "good")
        if test_dir.is_dir()
        else []
    )
    defects = []
    for sub in defect_dirs:
        images = _images(sub)
        mask_stems = {m.stem for m in _images(cat_dir / "ground_truth" / sub.name)}
        n_masks = sum(1 for img in images if f"{img.stem}_mask" in mask_stems)
        defects.append(
            DefectTypeStats(
                name=sub.name,
                n_images=len(images),
                n_masks=n_masks,
                ontology_candidate=suggest_ontology(sub.name),
            )
        )
    sample = (train_good or test_good)[:1]
    image_size = None
    if sample:
        with Image.open(sample[0]) as img:
            image_size = img.size
    return CategoryStats(
        category=cat_dir.name,
        n_train_good=len(train_good),
        n_test_good=len(test_good),
        defect_types=tuple(defects),
        image_size=image_size,
    )


def scan_mvtec(root: Path) -> list[CategoryStats]:
    if not root.is_dir():
        raise FileNotFoundError(f"veri kökü bulunamadı: {root}")
    categories = sorted(p for p in root.iterdir() if (p / "train").is_dir())
    if not categories:
        raise FileNotFoundError(f"{root} altında 'train/' içeren kategori yok")
    return [scan_category(c) for c in categories]


def coverage_table(stats: list[CategoryStats]) -> pd.DataFrame:
    rows = []
    for s in stats:
        candidates = sorted(
            {d.ontology_candidate.value for d in s.defect_types}
            - {DefectLabel.UNKNOWN_ANOMALY.value}
        )
        rows.append(
            {
                "category": s.category,
                "n_train_good": s.n_train_good,
                "n_test_good": s.n_test_good,
                "n_test_anomalous": s.n_test_anomalous,
                "n_defect_types": len(s.defect_types),
                "mask_coverage": round(s.mask_coverage, 3),
                "image_w": s.image_size[0] if s.image_size else None,
                "image_h": s.image_size[1] if s.image_size else None,
                "ontology_candidates": ",".join(candidates),
                "defect_types": ",".join(d.name for d in s.defect_types),
            }
        )
    return pd.DataFrame(rows)


def coverage_markdown(stats: list[CategoryStats]) -> str:
    table = coverage_table(stats)
    header = "| " + " | ".join(table.columns) + " |"
    divider = "|" + "---|" * len(table.columns)
    body = [
        "| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |"
        for row in table.itertuples(index=False)
    ]
    note = (
        "\n> `ontology_candidates` anahtar kelime eşleşmesidir ve doğrulanmamış adaydır; "
        "semantik kusur iddiası için uzman/etiket doğrulaması gerekir (needs §5.1).\n"
    )
    return "\n".join([header, divider, *body]) + "\n" + note
```

`src/adapt_vision/interfaces/cli.py`:
```python
"""`adapt` komut satırı arayüzü (needs §17)."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from adapt_vision.data.mvtec_scan import coverage_markdown, scan_mvtec

app = typer.Typer(help="ADAPT-Vision AI komut satırı", no_args_is_help=True)


@app.callback()
def main() -> None:
    """ADAPT-Vision AI araçları."""


@app.command("scan-mvtec")
def scan_mvtec_cmd(
    root: Annotated[Path, typer.Argument(help="MVTec AD kök dizini")],
    out: Annotated[Path | None, typer.Option(help="Markdown rapor yolu")] = None,
) -> None:
    """Kategori/kusur/maske kapsam raporu üretir (kategori seçimi için)."""
    try:
        stats = scan_mvtec(root)
    except FileNotFoundError as exc:
        typer.echo(f"Hata: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    report = coverage_markdown(stats)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
    typer.echo(report)
```

- [ ] **Step 5: Testlerin geçtiğini doğrula**

Run: `uv run pytest tests/unit/test_mvtec_scan.py tests/integration -v`
Expected: tümü PASS

- [ ] **Step 6: Commit**
```bash
git add src/adapt_vision tests
git commit -m "feat(data): MVTec kapsam tarayıcısı ve adapt CLI (PB-07)"
```

---

### Task 8: Ortam yakalama, zamanlama ölçümü ve Colab pilot notebook'u (PB-08)

**Files:**
- Create: `src/adapt_vision/execution/__init__.py` (boş), `src/adapt_vision/execution/environment.py`, `src/adapt_vision/execution/benchmark.py`, `notebooks/colab_pilot.ipynb`
- Modify: `src/adapt_vision/interfaces/cli.py` (yeni `env` komutu)
- Test: `tests/unit/test_environment.py`, `tests/unit/test_benchmark.py`, `tests/integration/test_cli.py` (yeni test)

**Interfaces:**
- Consumes: Task 2 `DomainModel`.
- Produces: `capture_environment(repo_dir: Path | None = None) -> dict[str, Any]` (anahtarlar: `schema_version, captured_at, python, implementation, platform, machine, cpu_count, packages, git, torch`); `TimingResult(label, warmup, iterations, p50_seconds, p95_seconds, mean_seconds, context)`; `time_callable(step, *, label, warmup=3, iterations=20, sync=None, context=None, clock=time.perf_counter) -> TimingResult`; CLI `adapt env [--out PATH]`.

- [ ] **Step 1: Başarısız testleri yaz**

`tests/unit/test_environment.py`:
```python
import json

from adapt_vision.execution.environment import capture_environment


def test_environment_has_reproducibility_fields(tmp_path):
    info = capture_environment(repo_dir=tmp_path)  # git deposu olmayan dizin
    assert {"schema_version", "captured_at", "python", "platform", "cpu_count",
            "packages", "git", "torch"} <= info.keys()
    assert info["git"] == {"commit": None, "dirty": None}
    assert "pydantic" in info["packages"] and info["packages"]["pydantic"]
    json.dumps(info)  # JSON'a yazılabilir olmalı


def test_environment_never_captures_env_var_values(monkeypatch, tmp_path):
    """NFR-09: gizli anahtarlar kayda girmez."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-very-secret-value")
    assert "sk-test-very-secret-value" not in json.dumps(capture_environment(repo_dir=tmp_path))
```

`tests/unit/test_benchmark.py`:
```python
import pytest

from adapt_vision.execution.benchmark import time_callable


def test_time_callable_uses_only_measured_iterations():
    calls = []
    ticks = iter([0.0, 1.0, 10.0, 12.0, 20.0, 23.0])  # süreler: 1, 2, 3
    syncs = []
    result = time_callable(
        lambda: calls.append(1), label="probe", warmup=2, iterations=3,
        sync=lambda: syncs.append(1), context={"batch": 8}, clock=lambda: next(ticks),
    )
    assert len(calls) == 5 and len(syncs) == 5  # 2 warm-up + 3 ölçüm
    assert result.p50_seconds == pytest.approx(2.0)
    assert result.mean_seconds == pytest.approx(2.0)
    assert result.p95_seconds == pytest.approx(2.9)
    assert result.context == {"batch": 8}
    assert (result.warmup, result.iterations) == (2, 3)


@pytest.mark.parametrize("warmup,iterations", [(-1, 3), (0, 0)])
def test_time_callable_rejects_invalid_counts(warmup, iterations):
    with pytest.raises(ValueError):
        time_callable(lambda: None, label="x", warmup=warmup, iterations=iterations)
```

`tests/integration/test_cli.py` dosyasının sonuna ekle:
```python
def test_env_command_writes_json(tmp_path):
    import json

    out = tmp_path / "env.json"
    result = runner.invoke(app, ["env", "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "packages" in json.loads(out.read_text(encoding="utf-8"))
```

- [ ] **Step 2: Başarısız olduğunu gör**

Run: `uv run pytest tests/unit/test_environment.py tests/unit/test_benchmark.py tests/integration -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'adapt_vision.execution'`

- [ ] **Step 3: Implementasyon**

`src/adapt_vision/execution/environment.py`:
```python
"""Run ortamı kaydı (NFR-01, NFR-07). Ortam değişkeni DEĞERLERİ kaydedilmez (NFR-09)."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

KEY_PACKAGES = (
    "adapt-vision", "numpy", "pandas", "pillow", "pyarrow", "pydantic", "typer",
    "torch", "torchvision", "anomalib", "mlflow", "optuna",
)


def _package_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for name in KEY_PACKAGES:
        try:
            versions[name] = version(name)
        except PackageNotFoundError:
            versions[name] = None
    return versions


def _git(repo_dir: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args], cwd=repo_dir, capture_output=True, text=True, timeout=10, check=False
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def _git_info(repo_dir: Path) -> dict[str, Any]:
    commit = _git(repo_dir, "rev-parse", "HEAD")
    if commit is None:
        return {"commit": None, "dirty": None}
    status = _git(repo_dir, "status", "--porcelain")
    return {"commit": commit, "dirty": None if status is None else bool(status)}


def _torch_info() -> dict[str, Any]:
    try:
        import torch
    except ImportError:
        return {"available": False}
    cuda = torch.cuda.is_available()
    devices = []
    if cuda:
        for i in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(i)
            devices.append({"name": props.name, "total_memory_bytes": props.total_memory})
    return {
        "available": True,
        "version": torch.__version__,
        "cuda_available": cuda,
        "cuda_version": torch.version.cuda,
        "cudnn_version": torch.backends.cudnn.version() if cuda else None,
        "devices": devices,
    }


def capture_environment(repo_dir: Path | None = None) -> dict[str, Any]:
    repo_dir = repo_dir or Path.cwd()
    return {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "python": sys.version,
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "packages": _package_versions(),
        "git": _git_info(repo_dir),
        "torch": _torch_info(),
    }
```

`src/adapt_vision/execution/benchmark.py`:
```python
"""Gecikme ölçümü (NFR-06, NFR-07): warm-up, iterasyon ve bağlam her zaman kaydedilir."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np
from pydantic import Field, NonNegativeInt, PositiveInt

from adapt_vision.domain.base import DomainModel


class TimingResult(DomainModel):
    label: str
    warmup: NonNegativeInt
    iterations: PositiveInt
    p50_seconds: float
    p95_seconds: float
    mean_seconds: float
    context: dict[str, Any] = Field(default_factory=dict)


def time_callable(
    step: Callable[[], object],
    *,
    label: str,
    warmup: int = 3,
    iterations: int = 20,
    sync: Callable[[], None] | None = None,
    context: Mapping[str, Any] | None = None,
    clock: Callable[[], float] = time.perf_counter,
) -> TimingResult:
    """`sync` GPU'da asenkron çekirdekleri beklemek için verilir (örn. torch.cuda.synchronize)."""
    if warmup < 0 or iterations < 1:
        raise ValueError("warmup >= 0 ve iterations >= 1 olmalı")
    for _ in range(warmup):
        step()
        if sync is not None:
            sync()
    durations = []
    for _ in range(iterations):
        start = clock()
        step()
        if sync is not None:
            sync()
        durations.append(clock() - start)
    arr = np.asarray(durations, dtype=float)
    return TimingResult(
        label=label,
        warmup=warmup,
        iterations=iterations,
        p50_seconds=float(np.percentile(arr, 50)),
        p95_seconds=float(np.percentile(arr, 95)),
        mean_seconds=float(arr.mean()),
        context=dict(context or {}),
    )
```

`src/adapt_vision/interfaces/cli.py` dosyasına ekle (import'lar en üste, komut en alta):
```python
import json

from adapt_vision.execution.environment import capture_environment


@app.command("env")
def env_cmd(
    out: Annotated[Path | None, typer.Option(help="JSON çıktı yolu")] = None,
) -> None:
    """Yeniden üretim için ortam bilgisini kaydeder (NFR-01)."""
    text = json.dumps(capture_environment(), indent=2, ensure_ascii=False)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    typer.echo(text)
```

- [ ] **Step 4: Testlerin geçtiğini doğrula**

Run: `uv run pytest tests/unit/test_environment.py tests/unit/test_benchmark.py tests/integration -v`
Expected: tümü PASS

- [ ] **Step 5: Colab pilot notebook'unu yaz** — `notebooks/colab_pilot.ipynb`. Hücreler sırasıyla:
  1. (markdown) Amaç: needs §25 "Gerçek GPU/CPU ve toplam kaynak — Hafta 1" kararı için ölçüm; NFR-07 alanları.
  2. (code) `REPO_URL` ve `DRIVE_OUT` ayarı; Drive bağlama; depoyu klonlama; `pip install -e .`.
  3. (code) `capture_environment()` → `DRIVE_OUT/env.json`.
  4. (code) PatchCore varsayılan backbone'u `torchvision.models.wide_resnet50_2(weights="IMAGENET1K_V1")` ile `time_callable` kullanarak 256×256, batch 1 ve 8 için ileri geçiş ölçümü; `torch.cuda.synchronize` sync; tepe VRAM; sonuç `DRIVE_OUT/pilot_timing.json`.
  5. (markdown) Sonuçların `docs/scrum/sprint-1/pilot_results.md` dosyasına işlenmesi talimatı.

Hücre 2 kodu:
```python
REPO_URL = "https://github.com/KULLANICI_ADI/adapt-vision-ai.git"  # push ettiğiniz depo
DRIVE_OUT = "/content/drive/MyDrive/adapt-vision/pilot"

from google.colab import drive
drive.mount("/content/drive")
!git clone -q {REPO_URL} /content/adapt-vision-ai
%cd /content/adapt-vision-ai
!pip install -q -e .
import os; os.makedirs(DRIVE_OUT, exist_ok=True)
```
Hücre 3 kodu:
```python
import json
from pathlib import Path
from adapt_vision.execution.environment import capture_environment
env = capture_environment(Path("/content/adapt-vision-ai"))
Path(DRIVE_OUT, "env.json").write_text(json.dumps(env, indent=2))
env["torch"]
```
Hücre 4 kodu:
```python
import torch, torchvision
from adapt_vision.execution.benchmark import time_callable
assert torch.cuda.is_available(), "Runtime > Change runtime type > GPU seçin"
model = torchvision.models.wide_resnet50_2(weights="IMAGENET1K_V1").eval().cuda()
results = []
for batch in (1, 8):
    x = torch.randn(batch, 3, 256, 256, device="cuda")
    torch.cuda.reset_peak_memory_stats()
    with torch.inference_mode():
        r = time_callable(lambda: model(x), label=f"wrn50_fwd_b{batch}", warmup=5, iterations=30,
                          sync=torch.cuda.synchronize,
                          context={"input": [batch, 3, 256, 256], "dtype": "float32",
                                   "device": torch.cuda.get_device_name(0)})
    row = r.model_dump()
    row["peak_vram_bytes"] = torch.cuda.max_memory_allocated()
    results.append(row)
Path(DRIVE_OUT, "pilot_timing.json").write_text(json.dumps(results, indent=2))
results
```

- [ ] **Step 6: Notebook JSON'unun geçerli olduğunu doğrula**

Run: `uv run python -c "import json;nb=json.load(open('notebooks/colab_pilot.ipynb',encoding='utf-8'));print(len(nb['cells']),'cells')"`
Expected: `5 cells`

- [ ] **Step 7: Commit**
```bash
git add src/adapt_vision/execution src/adapt_vision/interfaces/cli.py notebooks tests
git commit -m "feat(execution): ortam kaydı, gecikme ölçümü ve Colab pilot notebook'u (PB-08)"
```

---

### Task 9: Tez protokol ve karar belgeleri (PB-09)

**Files:**
- Create: `README.md`, `docs/decisions/ADR-001-anomalib-adapter.md` … `ADR-008-graphify.md`, `docs/protocol.md`, `docs/literature_matrix.md`, `docs/data_card.md`, `docs/risk_register.md`

**Interfaces:**
- Consumes: spec §1 ADR tablosu; needs §3, §5, §12, §13, §23, §25, §26.
- Produces: S2+ maddelerinin referans aldığı protokol v0 (dondurulacak alanlar ve karar tarihleri), literatür matrisi şablonu, veri kartı, risk kaydı.

- [ ] **Step 1: ADR dosyalarını yaz.** Her ADR şu başlıkları içerir: `Durum` (Kabul edildi, 2026-11-10), `Bağlam`, `Karar`, `Sonuçlar`, `Reddedilen alternatifler`, `İlgili gereksinimler`. İçerik spec §1 tablosundaki satırın genişletilmiş hâlidir.
- [ ] **Step 2: `docs/protocol.md` (v0, TASLAK)** — bölümler: araştırma soruları RQ1–RQ5 ve hipotezler (needs §3); veri rejimi ve split kuralları (§5.3); ana metrik `macro image-AUROC (dev kategorileri)` ve koruma metrikleri (§11.2); kabul kapısı önerileri `min kazanım 0,005`, `temiz gerileme ≤0,01` (§11.4); durma kuralı; E ve B grupları (§12.1); asgari deney matrisi (§12.2); ablation (§12.3); istatistik planı (§13); dondurma adımları (§12.4); her açık parametre için “karar sprinti” sütunlu tablo (needs §25 tarihleri sprintlere eşlenmiş). Belge başında: “Dondurulmadı; değişiklikler `decision_id` ile kaydedilir”.
- [ ] **Step 3: `docs/literature_matrix.md`** — needs §26 sütunlarıyla tablo; S1–S6 satırları ve tarama kuyruğundaki referans adayları (TPE/Bergstra 2011, Hyperband/Li 2018, BOHB/Falkner 2018, Optuna/Akiba 2019, LinUCB/Li 2010, MLAgentBench/Huang 2024, Anomalib/Akcay 2022, data-centric AI survey/Zha 2023) — tümü `Durum: doğrulanacak` etiketiyle; doğrulanmadan özgünlük iddiası yasağı notu.
- [ ] **Step 4: `docs/data_card.md`** — MVTec AD (15 kategori, resmi bölünmeler; lisans indirilen dosyadan doğrulanacak), VisA (CC BY 4.0, S2 kaynağı); kusur hedefi kapsam matrisi (needs §5.1 tablosu, “Durum” sütunu `scan-mvtec` raporu sonrası doldurulur); korozyonun MVTec AD'de doğrudan sınıf olarak bulunmadığı ve semantik iddiadan çekinileceği notu; kategori seçim kuralı (önceden kayıtlı ölçütler: ≥ belirli maske kapsamı, kusur tipi çeşitliliği, hesaplama maliyeti; sonuç görülmeden).
- [ ] **Step 5: `docs/risk_register.md`** — needs §23 tablosu + `Tetikleyici`, `Sahip`, `Durum`, `Son gözden geçirme` sütunları.
- [ ] **Step 6: `README.md`** — amaç (1 paragraf), hızlı başlangıç (`uv sync`, `.env` ayarı, `uv run pytest`, `uv run adapt scan-mvtec`), dizin yapısı, Scrum belgelerine bağlantılar, iddia sınırları özeti (needs §2.1).
- [ ] **Step 7: Commit**
```bash
git add README.md docs
git commit -m "docs: protokol v0, ADR'ler, literatür matrisi, veri kartı ve risk kaydı (PB-09)"
```

---

### Task 10: Sprint kapanış doğrulaması ve graphify

**Files:**
- Create: `docs/scrum/sprint-1/review.md`, `docs/scrum/sprint-1/retro.md`
- Modify: `docs/scrum/product_backlog.md` (durumlar)

- [ ] **Step 1: Tam doğrulama**

Run: `uv run pytest --cov=adapt_vision --cov-report=term-missing` ve `uv run ruff check .`
Expected: tüm testler PASS, ruff hatasız; kapsama yüzdesi review'a yazılır.

- [ ] **Step 2: Bilgi grafiği**

Run: `graphify update .`
Expected: `graphify-out/` altında graph.json ve rapor; en bağlantılı düğümler (`graphify god-nodes`) review'a eklenir.

- [ ] **Step 3: Review ve retro yaz** — review: sprint hedefi, tamamlanan PB maddeleri, test/kapsama sayıları, graphify özeti, PO aksiyonları (MVTec indirme + `adapt scan-mvtec`, GitHub'a push + Colab pilot), çıkış kapısı durumu. Retro: iyi giden / iyileştirilecek / S2 için aksiyon.

- [ ] **Step 4: Commit**
```bash
git add docs/scrum graphify-out
git commit -m "docs(scrum): Sprint 1 review, retro ve bilgi grafiği"
```
