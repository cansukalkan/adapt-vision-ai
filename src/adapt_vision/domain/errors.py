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
    PERMISSION_DENIED = "PERMISSION_DENIED"
    STALE_STATE = "STALE_STATE"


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
