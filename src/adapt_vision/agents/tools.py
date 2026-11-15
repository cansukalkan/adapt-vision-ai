"""Ajan araçlarının ortak sözleşmesi.

Her araç bir ``ToolResult`` döndürür. Kullanıcıya gösterilen ``summary`` sade Türkçedir;
ayrıntılar ``output`` alanındadır. Hata durumunda ``error_code`` needs §17'deki kodlardan biridir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolResult:
    ok: bool
    summary: str
    output: dict[str, Any] = field(default_factory=dict)
    error_code: str | None = None
    flags: list[str] = field(default_factory=list)
