"""Sürümlü prompt kaydı (ADR-005, ADR-011 §3; needs §12.4 dondurma).

Dosya düzeni `<kök>/<prompt_id>/<sürüm>.json` şeklindedir. Sistem metni değişken içermez: prompt
önbelleğine giren sabit önektir (ADR-011 §5). Kullanıcı şablonu `string.Template` (`$ad`)
kullanır; JSON içindeki süslü parantezler güvenlidir. Eksik veya fazla değişken hatadır.
Protokol dondurmasında `manifest()` ile her sürümün SHA-256'sı kaydedilir.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from string import Template
from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from adapt_vision.domain.agents import RoleId
from adapt_vision.domain.base import DomainModel, Identifier
from adapt_vision.storage.hashing import sha256_json

Version = Annotated[str, StringConstraints(pattern=r"^v[1-9][0-9]*$")]


class PromptTemplate(DomainModel):
    prompt_id: Identifier
    version: Version
    role: RoleId
    system: str = Field(min_length=1)
    user: str = Field(min_length=1)

    @model_validator(mode="after")
    def _templates(self) -> PromptTemplate:
        if Template(self.system).get_identifiers():
            raise ValueError("sistem metni değişken içeremez (önbellek öneki, ADR-011 §5)")
        if not Template(self.user).is_valid():
            raise ValueError("geçersiz kullanıcı şablonu")
        return self

    @property
    def variables(self) -> frozenset[str]:
        return frozenset(Template(self.user).get_identifiers())

    def render(self, variables: Mapping[str, str]) -> str:
        given = set(variables)
        if given != self.variables:
            raise ValueError(f"{self.prompt_id}@{self.version}: eksik "
                             f"{sorted(self.variables - given)}, fazla "
                             f"{sorted(given - self.variables)}")
        return Template(self.user).substitute({k: str(v) for k, v in variables.items()})


class PromptRegistry:
    def __init__(self, root: Path, pins: Mapping[str, str] | None = None) -> None:
        self._items: dict[tuple[str, str], PromptTemplate] = {}
        for path in sorted(root.glob("*/*.json")):
            prompt = PromptTemplate.model_validate_json(path.read_text(encoding="utf-8"))
            if (prompt.prompt_id, prompt.version) != (path.parent.name, path.stem):
                raise ValueError(f"{path}: dosya adı prompt kimliği/sürümüyle uyuşmuyor")
            self._items[(prompt.prompt_id, prompt.version)] = prompt
        self.pins = dict(pins or {})

    def versions(self, prompt_id: str) -> list[str]:
        found = [v for (pid, v) in self._items if pid == prompt_id]
        return sorted(found, key=lambda v: int(v[1:]))

    def get(self, prompt_id: str, version: str | None = None) -> PromptTemplate:
        known = self.versions(prompt_id)
        chosen = version or self.pins.get(prompt_id) or (known[-1] if known else None)
        if chosen is None or (prompt_id, chosen) not in self._items:
            raise KeyError(f"prompt yok: {prompt_id}@{chosen}")
        return self._items[(prompt_id, chosen)]

    @staticmethod
    def sha256(prompt: PromptTemplate) -> str:
        return sha256_json(prompt.model_dump(mode="json"))

    def manifest(self) -> dict[str, str]:
        return {f"{pid}@{v}": self.sha256(p) for (pid, v), p in sorted(self._items.items())}
