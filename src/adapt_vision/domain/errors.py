"""Yapılandırılmış hata kodları (needs §17).

Her hata makinenin okuyacağı bir kod ve insanın okuyacağı bir Türkçe mesaj taşır.
"""

from __future__ import annotations

from enum import StrEnum


class ErrorCode(StrEnum):
    INVALID_SCHEMA = "INVALID_SCHEMA"
    NOT_FOUND = "NOT_FOUND"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    DB_UNAVAILABLE = "DB_UNAVAILABLE"
    SCHEMA_MISMATCH = "SCHEMA_MISMATCH"
    FILE_NOT_ALLOWED = "FILE_NOT_ALLOWED"
    ARTIFACT_MISMATCH = "ARTIFACT_MISMATCH"
    SPLIT_VIOLATION = "SPLIT_VIOLATION"
    QUALITY_BLOCKED = "QUALITY_BLOCKED"
    SESSION_REQUIRED = "SESSION_REQUIRED"
    TOOL_ERROR = "TOOL_ERROR"
    UNAUTHORIZED = "UNAUTHORIZED"
    RATE_LIMITED = "RATE_LIMITED"


class AppError(Exception):
    def __init__(self, code: ErrorCode, message: str, http_status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status

    def to_dict(self) -> dict[str, dict[str, str]]:
        return {"error": {"code": self.code.value, "message": self.message}}


def not_found(what: str, identifier: str) -> AppError:
    return AppError(ErrorCode.NOT_FOUND, f"{what} bulunamadı: {identifier}", 404)
