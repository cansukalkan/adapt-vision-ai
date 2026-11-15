"""HTTP API (FastAPI) ve 3D ofisin statik dosyaları.

Tarayıcı veri tabanına doğrudan bağlanmaz; her şey bu API'den geçer.
Bütün adresler ``/api`` ile başlar. ``frontend/dist`` varsa ofis ``/`` adresinde açılır.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from adapt_vision import __version__
from adapt_vision.config import Settings, get_settings
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.domain.schemas import (
    CASE_STATUS_LABELS,
    AssetOut,
    CaseCreate,
    CaseOut,
    EventOut,
    EventPage,
    Health,
    OfficeState,
)
from adapt_vision.office.layout import Layout, derive_agent_states, load_layout
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import (
    EXPECTED_REVISION,
    current_revision,
    make_engine,
    make_session_factory,
    session_scope,
)
from adapt_vision.storage.models import Asset, Case, Event

ROLE_EVENT_WINDOW = 500


def _asset_out(asset: Asset) -> AssetOut:
    return AssetOut(
        id=asset.id,
        category=asset.category,
        defect_type=asset.defect_type,
        is_anomaly=asset.is_anomaly,
        official_split=asset.official_split,
        width=asset.width,
        height=asset.height,
        sha256=asset.sha256,
        source_id=asset.source_id,
        image_url=f"/api/assets/{asset.id}/image",
        mask_url=f"/api/assets/{asset.id}/mask" if asset.mask_uri else None,
    )


def _case_out(case: Case, asset: Asset) -> CaseOut:
    return CaseOut(
        id=case.id,
        asset_id=case.asset_id,
        title=case.title,
        note=case.note,
        status=case.status,
        status_label=CASE_STATUS_LABELS.get(case.status, case.status),
        created_at=case.created_at,
        asset=_asset_out(asset),
    )


def _safe_file(settings: Settings, relative_uri: str) -> Path:
    """Dosyayı yalnız izinli köklerden (demo/ ve data/raw/) verir."""
    root = settings.project_root.resolve()
    candidate = (root / relative_uri).resolve()
    allowed = [(root / "demo").resolve(), settings.raw_root.resolve()]
    if not any(candidate.is_relative_to(base) for base in allowed):
        raise AppError(ErrorCode.FILE_NOT_ALLOWED, "Bu dosyaya erişim izni yok.", 403)
    if not candidate.is_file():
        raise AppError(ErrorCode.ARTIFACT_MISMATCH, "Kayıtlı dosya diskte bulunamadı.", 404)
    return candidate


def build_router() -> APIRouter:
    router = APIRouter(prefix="/api")

    def get_session(request: Request) -> Iterator[Session]:
        with session_scope(request.app.state.session_factory) as session:
            yield session

    @router.get("/health", response_model=Health)
    def health(request: Request) -> JSONResponse:
        try:
            revision = current_revision(request.app.state.engine)
        except DBAPIError:
            body = Health(status="unavailable", database="unavailable", schema_revision=None,
                          expected_revision=EXPECTED_REVISION)
            return JSONResponse(body.model_dump(), status_code=503)
        ok = revision == EXPECTED_REVISION
        body = Health(status="ok" if ok else "schema_mismatch", database="ok",
                      schema_revision=revision, expected_revision=EXPECTED_REVISION)
        return JSONResponse(body.model_dump(), status_code=200 if ok else 503)

    @router.get("/assets", response_model=list[AssetOut])
    def list_assets(session: Session = Depends(get_session)) -> list[AssetOut]:
        return [_asset_out(a) for a in repo.list_assets(session)]

    @router.get("/assets/{asset_id}/image")
    def asset_image(asset_id: str, request: Request,
                    session: Session = Depends(get_session)) -> FileResponse:
        asset = repo.get_asset(session, asset_id)
        return FileResponse(_safe_file(request.app.state.settings, asset.raw_uri),
                            media_type=asset.mime)

    @router.get("/assets/{asset_id}/mask")
    def asset_mask(asset_id: str, request: Request,
                   session: Session = Depends(get_session)) -> FileResponse:
        asset = repo.get_asset(session, asset_id)
        if not asset.mask_uri:
            raise AppError(ErrorCode.NOT_FOUND, "Bu görüntünün maskesi yok.", 404)
        return FileResponse(_safe_file(request.app.state.settings, asset.mask_uri),
                            media_type="image/png")

    @router.post("/cases", response_model=CaseOut, status_code=201)
    def create_case(body: CaseCreate, session: Session = Depends(get_session)) -> JSONResponse:
        asset = repo.get_asset(session, body.asset_id)
        title = (body.title or "").strip() or f"{asset.category} incelemesi"
        case, created = repo.create_case(session, asset.id, title, body.note,
                                         body.idempotency_key)
        payload = _case_out(case, asset).model_dump(mode="json")
        return JSONResponse(payload, status_code=201 if created else 200)

    @router.get("/cases", response_model=list[CaseOut])
    def list_cases(limit: int = Query(50, ge=1, le=200),
                   session: Session = Depends(get_session)) -> list[CaseOut]:
        cases = repo.list_cases(session, limit)
        assets = {a.id: a for a in session.scalars(
            select(Asset).where(Asset.id.in_({c.asset_id for c in cases})))}
        return [_case_out(c, assets[c.asset_id]) for c in cases]

    @router.get("/cases/{case_id}", response_model=CaseOut)
    def get_case(case_id: str, session: Session = Depends(get_session)) -> CaseOut:
        case = repo.get_case(session, case_id)
        return _case_out(case, repo.get_asset(session, case.asset_id))

    @router.get("/office/events", response_model=EventPage)
    def office_events(after_seq: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
                      session: Session = Depends(get_session)) -> EventPage:
        events = repo.list_events_after(session, after_seq, limit)
        return EventPage(events=[EventOut.model_validate(e, from_attributes=True)
                                 for e in events],
                         last_seq=repo.last_event_seq(session))

    @router.get("/office/layout", response_model=Layout)
    def office_layout(request: Request) -> Layout:
        return request.app.state.layout

    @router.get("/office/state", response_model=OfficeState)
    def office_state(request: Request, session: Session = Depends(get_session)) -> OfficeState:
        role_events = session.scalars(
            select(Event).where(Event.role_id.is_not(None))
            .order_by(Event.seq.desc()).limit(ROLE_EVENT_WINDOW)
        )
        return OfficeState(
            mode="live",
            server_time=datetime.now(UTC),
            last_seq=repo.last_event_seq(session),
            agents=derive_agent_states(request.app.state.layout, role_events),
        )

    return router


_NO_FRONTEND = """<!doctype html><html lang="tr"><meta charset="utf-8">
<title>ADAPT-Vision AI</title><body style="font-family:sans-serif;padding:2rem">
<h1>ADAPT-Vision AI API çalışıyor</h1>
<p>3D ofis henüz derlenmedi. <code>frontend</code> klasöründe <code>npm run build</code>
çalıştırıp sunucuyu yeniden başlatın. API belgeleri: <a href="/docs">/docs</a></p></body></html>"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="ADAPT-Vision AI", version=__version__,
                  description="Görsel muayene vakaları ve 3D ajan ofisi API'si")
    app.state.settings = settings
    app.state.engine = make_engine(settings.database_url)
    app.state.session_factory = make_session_factory(app.state.engine)
    app.state.layout = load_layout()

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

    app.include_router(build_router())

    if settings.frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dist, html=True), name="office")
    else:
        @app.get("/", include_in_schema=False)
        def _index() -> HTMLResponse:
            return HTMLResponse(_NO_FRONTEND)

    return app
