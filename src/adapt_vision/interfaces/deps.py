"""API uçlarının ortak yardımcıları: veri tabanı oturumu ve güvenli dosya sunumu."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from fastapi import Request
from sqlalchemy.orm import Session

from adapt_vision.config import Settings
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.storage.db import session_scope


def get_session(request: Request) -> Iterator[Session]:
    with session_scope(request.app.state.session_factory) as session:
        yield session


def safe_file(settings: Settings, relative_uri: str, roots: tuple[str, ...]) -> Path:
    """Dosyayı yalnız izinli köklerden verir; ``../`` ile kök dışına çıkılamaz."""
    root = settings.project_root.resolve()
    candidate = (root / relative_uri).resolve()
    allowed = []
    for name in roots:
        allowed.append(settings.raw_root.resolve() if name == "raw" else (root / name).resolve())
    if not any(candidate.is_relative_to(base) for base in allowed):
        raise AppError(ErrorCode.FILE_NOT_ALLOWED, "Bu dosyaya erişim izni yok.", 403)
    if not candidate.is_file():
        raise AppError(ErrorCode.ARTIFACT_MISMATCH, "Kayıtlı dosya diskte bulunamadı.", 404)
    return candidate
