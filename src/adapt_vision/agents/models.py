"""Model yönlendirme: rol kademesi → sıralı model zinciri (ADR-009 §2–3, ADR-011 §3).

Model kimlikleri yalnız `configs/agents/models.json` içindedir; domain ve politika kodu sağlayıcıyı
bilmez. Deney boyunca zincir değişmez; değişirse yeni protokol sürümü gerekir (ADR-009 §3).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import Field, PositiveInt, model_validator

from adapt_vision.domain.agents import Tier
from adapt_vision.domain.base import DomainModel

LLMTier = Literal["reasoning", "light"]
Effort = Literal["low", "medium", "high", "xhigh", "max"]
_TIERS = ("reasoning", "light")


class ModelsConfig(DomainModel):
    version: str = Field(min_length=1)
    tiers: dict[LLMTier, tuple[str, ...]]
    effort: dict[LLMTier, Effort]
    max_output_tokens: dict[LLMTier, PositiveInt]
    server_side_fallback: bool = True
    revisions: dict[str, str] = Field(default_factory=dict)  # yerel model → sürüm/SHA-256
    local: dict[str, str] = Field(default_factory=dict)  # GGUF konumu: dir, file (DEC-006)

    @model_validator(mode="after")
    def _complete(self) -> ModelsConfig:
        tables = {"tiers": self.tiers, "effort": self.effort,
                  "max_output_tokens": self.max_output_tokens}
        for name, table in tables.items():
            missing = sorted(set(_TIERS) - set(table))
            if missing:
                raise ValueError(f"{name}: eksik kademe {missing}")
        for tier, models in self.tiers.items():
            if not models or len(set(models)) != len(models):
                raise ValueError(f"{tier}: boş veya tekrarlı model zinciri")
        return self


@dataclass(frozen=True)
class Route:
    tier: LLMTier
    models: tuple[str, ...]
    effort: Effort
    max_output_tokens: int


class ModelRouter:
    def __init__(self, config: ModelsConfig) -> None:
        self.config = config

    @classmethod
    def load(cls, path: Path) -> ModelRouter:
        return cls(ModelsConfig.model_validate_json(path.read_text(encoding="utf-8")))

    def route(self, tier: Tier) -> Route:
        if tier not in _TIERS:
            raise ValueError(f"'{tier}' kademesi LLM kullanmaz (ADR-009 §2)")
        c = self.config
        return Route(tier, c.tiers[tier], c.effort[tier], c.max_output_tokens[tier])
