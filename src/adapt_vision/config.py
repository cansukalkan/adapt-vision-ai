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
