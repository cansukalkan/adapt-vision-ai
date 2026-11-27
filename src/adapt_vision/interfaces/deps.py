"""API uçlarının ortak yardımcıları: veri tabanı oturumu ve güvenli dosya sunumu."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from adapt_vision.config import Settings
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.storage.db import session_scope


def get_session(request: Request) -> Iterator[Session]:
    """İstek başına bir transaction. Uçlar bunu ``SESSION`` ile
    kullanır: commit yanıt GÖNDERİLMEDEN önce yapılır. Varsayılan ("request") kapsamda commit
    yanıttan sonraya kalır; istemci yeni açtığı vakayı hemen okurken 404 alabilirdi
    (demo hazırlığında bir kez gözlendi)."""
    with session_scope(request.app.state.session_factory) as session:
        yield session


# Uçların ortak oturum bağımlılığı: commit yanıt gönderilmeden önce (scope="function").
SESSION = Depends(get_session, scope="function")


def research_file(request: Request, relative_uri: str) -> Path:
    """Görüntü/maske sunarken iki kontrol: izinli kök + final test kapısı.

    Kilitli split yoksa ham veriden (data/raw) hiçbir dosya sunulmaz; yalnız demo/ sunulur.
    """
    settings: Settings = request.app.state.settings
    path = safe_file(settings, relative_uri, ("demo", "raw"))
    guard = request.app.state.guard
    if guard is not None:
        guard.assert_research_access(path)
    elif path.is_relative_to(settings.raw_root.resolve()):
        raise AppError(ErrorCode.SPLIT_VIOLATION,
                       "Kilitli split olmadan ham veri sunulmaz ('adapt data lock-split').", 403)
    return path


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
