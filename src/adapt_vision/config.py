"""Çalışma zamanı ayarları.

Ayarlar önce ortam değişkenlerinden (``ADAPT_`` önekli), sonra proje kökündeki
``.env`` dosyasından okunur. Göreli veri yolları proje köküne göre çözülür.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATABASE_URL = "postgresql+psycopg://adapt:adapt_local_dev@127.0.0.1:5433/adapt"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ADAPT_",
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    project_root: Path = PROJECT_ROOT
    database_url: str = DEFAULT_DATABASE_URL
    data_root: Path = Field(default=Path("data"))
    # Final test görüntülerinin ayrı değerlendirme alanı. Proje klasörünün DIŞINDA olmalıdır.
    final_root: Path | None = None
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    # DEC-018 §1: net vakalar otomatik karar alır; sınıra yakın / çelişkili vakalar insana gider.
    auto_route: bool = True
    # DEC-019 §3: isteğe bağlı LLM açıklaması (karar vermez). Varsayılan kapalı.
    explain_llm: bool = False
    # DEC-021 §B: otomatik kararların rastgele denetime seçilme olasılığı.
    audit_rate: float = Field(default=0.10, ge=0.0, le=1.0)
    # API koruması (interfaces/guards.py). Anahtar ayarlı değilse yazma istekleri açıktır.
    api_key: str | None = None
    rate_limit_per_minute: int = Field(default=240, ge=0)  # 0 = kapalı
    # "json": API ve ajan süreci logları tek satırlık JSON (logging_setup.py).
    log_format: str = "text"

    @model_validator(mode="after")
    def _resolve_paths(self) -> Settings:
        if not self.data_root.is_absolute():
            self.data_root = self.project_root / self.data_root
        return self

    @property
    def raw_root(self) -> Path:
        """Değişmez ham veri alanı (salt-okunur kabul edilir)."""
        return self.data_root / "raw"

    @property
    def locked_split_file(self) -> Path:
        return self.project_root / "manifests" / "split_v1.json"

    @property
    def frontend_dist(self) -> Path:
        return self.project_root / "frontend" / "dist"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
