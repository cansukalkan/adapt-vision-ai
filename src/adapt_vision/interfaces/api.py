"""HTTP API (FastAPI) ve arayüzün statik dosyaları.

Tarayıcı veri tabanına doğrudan bağlanmaz; her şey bu API'den geçer.
Bütün adresler ``/api`` ile başlar. ``frontend/dist`` varsa arayüz ``/`` (Muayene) ve
``/ajanlar/`` (Ajanlar) ve ``/deneyler/`` (Deneyler) adreslerinde açılır.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import DBAPIError

from adapt_vision import __version__
from adapt_vision.config import Settings, get_settings
from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.data.split_lock import load_locked_split
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.domain.schemas import Health
from adapt_vision.interfaces import guards
from adapt_vision.interfaces.routes_a2a import build_a2a_router
from adapt_vision.interfaces.routes_cases import build_case_router
from adapt_vision.interfaces.routes_experiments import build_experiment_router
from adapt_vision.interfaces.routes_office import _worker_status, build_office_router
from adapt_vision.interfaces.routes_project import build_project_router
from adapt_vision.office.layout import load_layout
from adapt_vision.storage.db import (
    EXPECTED_REVISION,
    current_revision,
    make_engine,
    make_session_factory,
)

_NO_FRONTEND = """<!doctype html><html lang="tr"><meta charset="utf-8">
<title>ADAPT-Vision AI</title><body style="font-family:sans-serif;padding:2rem">
<h1>ADAPT-Vision AI API çalışıyor</h1>
<p>Arayüz henüz derlenmedi. <code>frontend</code> klasöründe <code>npm run build</code>
çalıştırıp sunucuyu yeniden başlatın. API belgeleri: <a href="/docs">/docs</a></p></body></html>"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="ADAPT-Vision AI", version=__version__,
                  description="Görsel muayene vakaları ve ajan ofisi API'si")
    app.state.settings = settings
    app.state.engine = make_engine(settings.database_url)
    app.state.session_factory = make_session_factory(app.state.engine)
    app.state.layout = load_layout()
    # Final test kapısı: kilitli split varsa ham veriden sunulan her dosya kontrol edilir.
    app.state.guard = (SplitGuard(load_locked_split(settings.locked_split_file),
                                  settings.raw_root / "mvtec_ad")
                       if settings.locked_split_file.is_file() else None)

    guards.install(app, settings.api_key, settings.rate_limit_per_minute)

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(exc.to_dict(), status_code=exc.http_status)

    @app.exception_handler(DBAPIError)
    async def _db_error(_: Request, exc: DBAPIError) -> JSONResponse:
        if exc.connection_invalidated or "connect" in str(exc.orig).lower():
            error = AppError(ErrorCode.DB_UNAVAILABLE,
                             "Veri tabanına ulaşılamıyor. 'docker compose up -d db' ile açın.",
                             503)
        else:
            error = AppError(ErrorCode.INVALID_SCHEMA, "Veri tabanı isteği reddetti.", 400)
        return JSONResponse(error.to_dict(), status_code=error.http_status)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        where = ".".join(str(p) for p in first.get("loc", []))
        error = AppError(ErrorCode.INVALID_SCHEMA,
                         f"Geçersiz istek: {where} — {first.get('msg', '')}", 422)
        return JSONResponse(error.to_dict(), status_code=422)

    @app.get("/api/health", response_model=Health)
    def health() -> JSONResponse:
        try:
            revision = current_revision(app.state.engine)
        except DBAPIError:
            body = Health(status="unavailable", database="unavailable", schema_revision=None,
                          expected_revision=EXPECTED_REVISION)
            return JSONResponse(body.model_dump(), status_code=503)
        ok = revision == EXPECTED_REVISION
        body = Health(status="ok" if ok else "schema_mismatch", database="ok",
                      schema_revision=revision, expected_revision=EXPECTED_REVISION)
        return JSONResponse(body.model_dump(), status_code=200 if ok else 503)

    @app.get("/api/health/live")
    def live() -> dict[str, str]:
        """Canlılık: süreç ayakta mı? Veri tabanına bakmaz (orkestratör yeniden başlatma
        kararı için)."""
        return {"status": "alive"}

    @app.get("/api/health/ready")
    def ready() -> JSONResponse:
        """Hazırlık: veri tabanı ve şema hazır mı; ajan süreci (worker) çevrimiçi mi?
        Worker kapalıysa API yine istek alabilir (vakalar kuyrukta bekler); bu yüzden
        hazırlığı düşürmez ama yanıtta açıkça bildirilir."""
        try:
            revision = current_revision(app.state.engine)
            with app.state.session_factory() as session:
                worker = _worker_status(session).model_dump(mode="json")
        except DBAPIError:
            return JSONResponse({"status": "not_ready", "database": "unavailable",
                                 "schema": None, "worker": None}, status_code=503)
        schema_ok = revision == EXPECTED_REVISION
        body = {"status": "ready" if schema_ok else "not_ready", "database": "ok",
                "schema": "ok" if schema_ok else "mismatch", "worker": worker}
        return JSONResponse(body, status_code=200 if schema_ok else 503)

    app.include_router(build_case_router())
    app.include_router(build_office_router())
    app.include_router(build_experiment_router())
    app.include_router(build_project_router())
    app.include_router(build_a2a_router())

    if settings.frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dist, html=True), name="ui")
    else:
        @app.get("/", include_in_schema=False)
        def _index() -> HTMLResponse:
            return HTMLResponse(_NO_FRONTEND)

    return app
