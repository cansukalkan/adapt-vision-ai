"""Muayene uçları: görüntüler, vakalar, analiz sonucu ve ısı haritaları."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from adapt_vision.agents import certification, explainer
from adapt_vision.agents.validator import STANDARD_NOTES
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.domain.schemas import (
    CASE_STATUS_LABELS,
    REVIEW_LABELS,
    REVIEW_TO_STATUS,
    AnalysisOut,
    AssetOut,
    CaseCreate,
    CaseOut,
    ReviewIn,
    ReviewOut,
    TrailStep,
)
from adapt_vision.interfaces.deps import SESSION, research_file, safe_file
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.models import AgentResult, Asset, Case, HumanReview, Prediction

REANALYZABLE = ("created", "failed", "awaiting_review", "analyzed", "approved", "rejected",
                "needs_evidence", "auto_decided")
# Otomatik karar alan vaka da insan tarafından açılıp düzeltilebilir (DEC-018 §1).
REVIEWABLE = ("awaiting_review", "needs_evidence", "auto_decided")


def asset_out(asset: Asset) -> AssetOut:
    return AssetOut(
        id=asset.id, category=asset.category, defect_type=asset.defect_type,
        is_anomaly=asset.is_anomaly, official_split=asset.official_split, width=asset.width,
        height=asset.height, sha256=asset.sha256, source_id=asset.source_id,
        image_url=f"/api/assets/{asset.id}/image",
        mask_url=f"/api/assets/{asset.id}/mask" if asset.mask_uri else None,
    )


def _analysis(prediction: Prediction | None, validate: AgentResult | None) -> AnalysisOut | None:
    if prediction is None:
        return None
    reference = prediction.normal_reference_max
    details = prediction.details or {}
    boundary = details.get("decision_threshold") or reference  # v1: sınır = normal referans
    ratio = round(prediction.score / boundary, 3) if boundary else None
    notes = list((validate.output or {}).get("notes", STANDARD_NOTES)) if validate else []
    position = None
    if boundary:
        position = "above" if prediction.score > boundary else "within"
    calibrated = details.get("threshold_source") not in (None, "normal_reference_max")
    return AnalysisOut(
        prediction_id=prediction.id, score=prediction.score, normal_reference_max=reference,
        ratio_to_reference=ratio, reference_position=position,
        decision_threshold=boundary, threshold_source=details.get("threshold_source"),
        predicted_defect=(prediction.score > boundary) if calibrated and boundary else None,
        model_metrics=details.get("model_metrics"),
        heatmap_url=f"/api/predictions/{prediction.id}/heatmap" if prediction.heatmap_uri else None,
        overlay_url=f"/api/predictions/{prediction.id}/overlay" if prediction.overlay_uri else None,
        model_version=prediction.model_version, notes=notes, created_at=prediction.created_at,
    )


CANDIDATE_LABELS = {"pending": "Onay bekliyor", "approved": "Onaylandı, bankaya ekleniyor",
                    "declined": "Geri çevrildi", "applied": "Bankaya eklendi",
                    "failed": "Eklenemedi"}


def _candidate_out(session: Session, c) -> dict:
    """Aday kuyruğu satırı (DEC-018 §2)."""
    return {"id": c.id, "case_id": c.case_id, "category": c.category, "status": c.status,
            "status_label": CANDIDATE_LABELS.get(c.status, c.status),
            "score": c.score, "threshold": c.threshold, "note": c.note,
            "image_url": f"/api/assets/{session.get(Case, c.case_id).asset_id}/image",
            "result": c.result or {},
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "decided_at": c.decided_at.isoformat() if c.decided_at else None}


def _consistency(result: AgentResult | None, case_id: str) -> dict | None:
    """Ek kanıt sonucu; kopya görüntüleri API adresiyle (dosya yolu dışarı verilmez)."""
    if result is None:
        return None
    out = {k: v for k, v in result.output.items() if k != "views"}
    out["status"] = result.status
    out["views"] = [{**{k: v for k, v in view.items() if k != "overlay_uri"},
                     "image_url": f"/api/cases/{case_id}/consistency/{i}"}
                    for i, view in enumerate(result.output.get("views", []))]
    return out


def _explanation_facts(prediction: Prediction | None, asset: Asset, quality: dict | None,
                       triage: AgentResult | None, verdict: AgentResult | None) -> dict | None:
    """Açıklama ajanının girdisi (DEC-019 §3): yalnız sayılar ve etiketler."""
    if prediction is None:
        return None
    details = prediction.details or {}
    threshold = details.get("decision_threshold") or prediction.normal_reference_max
    status = ((verdict.output or {}).get("verdict") or {}) if verdict else {}
    return explainer.facts_for(
        asset.category, prediction.score, threshold, details,
        (quality or {}).get("flags", []), triage.output if triage else None,
        status.get("status") if isinstance(status, dict) else None)


def case_out(session: Session, case: Case, asset: Asset, detailed: bool = False,
             llm_available: bool = False) -> CaseOut:
    prediction = session.scalars(
        select(Prediction).where(Prediction.case_id == case.id)
        .order_by(Prediction.created_at.desc()).limit(1)
    ).first()
    results: list[AgentResult] = []
    if detailed or prediction is not None:
        results = list(session.scalars(
            select(AgentResult).where(AgentResult.case_id == case.id)
            .order_by(AgentResult.created_at)
        ))
    latest = {r.step: r for r in results}  # aynı adım birden çok işte varsa en sonuncusu
    # Sprint 4'ten itibaren ölçümler Kalite Ölçümcüsü'nün adımında; eski vakalarda "data".
    data_step = latest.get("quality") or latest.get("data")
    quality = None
    if data_step is not None:
        quality = {"status": data_step.status, "summary": data_step.output.get("summary"),
                   "flags": data_step.output.get("flags", []),
                   "measurements": data_step.output.get("measurements"),
                   "blur_check": data_step.output.get("blur_check"),
                   "rules_version": data_step.output.get("rules_version")}
    route = latest.get("route_review")
    verdict_step = latest.get("validate")
    reviews = [ReviewOut(id=r.id, decision=r.decision,
                         decision_label=REVIEW_LABELS.get(r.decision, r.decision), note=r.note,
                         reviewer=r.reviewer, prediction_id=r.prediction_id,
                         created_at=r.created_at)
               for r in session.scalars(select(HumanReview).where(HumanReview.case_id == case.id)
                                        .order_by(HumanReview.created_at.desc()))]
    trail = [TrailStep(step=r.step, role_id=r.role_id, status=r.status,
                       summary=r.output.get("summary", ""), flags=r.output.get("flags", []),
                       duration_ms=r.duration_ms, created_at=r.created_at)
             for r in results] if detailed else []
    return CaseOut(
        id=case.id, asset_id=case.asset_id, title=case.title, note=case.note, status=case.status,
        status_label=CASE_STATUS_LABELS.get(case.status, case.status),
        analysis=_analysis(prediction, latest.get("validate")), quality=quality, trail=trail,
        route=({k: route.output.get(k) for k in ("route", "called", "not_called", "reasons",
                                                   "optional_steps")} if route else None),
        verdict=(verdict_step.output.get("verdict") if verdict_step else None),
        evidence=({k: latest["claim_check"].output.get(k) for k in
                   ("claims", "supported", "total", "unsupported")}
                  if latest.get("claim_check") else None),
        advice=({k: latest["maintenance"].output.get(k) for k in ("priority", "advice", "limits")}
                if latest.get("maintenance") else None),
        judge=({k: latest["judge"].output.get(k) for k in
                ("version", "passed", "score", "checks", "critical_failed")}
               if latest.get("judge") else None),
        consistency=_consistency(latest.get("consistency"), case.id),
        triage=({k: latest["triage"].output.get(k) for k in
                 ("route", "reasons", "decision", "rule", "ratio", "classic_above", "audit")}
                if "triage" in latest else None),
        explanation=(_template_explanation(_explanation_facts(
            prediction, asset, quality, latest.get("triage"), verdict_step), llm_available)
            if detailed else None),
        reviews=reviews,
        created_at=case.created_at, asset=asset_out(asset),
    )


def _template_explanation(facts: dict | None, llm_available: bool) -> dict | None:
    if facts is None:
        return None
    return {**explainer.explain(facts), "llm_available": llm_available}


def build_case_router() -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/assets", response_model=list[AssetOut])
    def list_assets(session: Session = SESSION) -> list[AssetOut]:
        return [asset_out(a) for a in repo.list_assets(session)]

    @router.get("/assets/{asset_id}/image")
    def asset_image(asset_id: str, request: Request,
                    session: Session = SESSION) -> FileResponse:
        asset = repo.get_asset(session, asset_id)
        return FileResponse(research_file(request, asset.raw_uri), media_type=asset.mime)

    @router.get("/assets/{asset_id}/mask")
    def asset_mask(asset_id: str, request: Request,
                   session: Session = SESSION) -> FileResponse:
        asset = repo.get_asset(session, asset_id)
        if not asset.mask_uri:
            raise AppError(ErrorCode.NOT_FOUND, "Bu görüntünün maskesi yok.", 404)
        return FileResponse(research_file(request, asset.mask_uri), media_type="image/png")

    @router.get("/predictions/{prediction_id}/{kind}")
    def prediction_image(prediction_id: str, kind: str, request: Request,
                         session: Session = SESSION) -> FileResponse:
        prediction = session.get(Prediction, prediction_id)
        if prediction is None or kind not in ("heatmap", "overlay"):
            raise AppError(ErrorCode.NOT_FOUND, "Isı haritası bulunamadı.", 404)
        uri = prediction.heatmap_uri if kind == "heatmap" else prediction.overlay_uri
        path = safe_file(request.app.state.settings, uri or "", ("artifacts",))
        return FileResponse(path, media_type="image/png")

    @router.get("/cases/{case_id}/consistency/{index}")
    def consistency_image(case_id: str, index: int, request: Request,
                          session: Session = SESSION) -> FileResponse:
        result = session.scalars(select(AgentResult).where(
            AgentResult.case_id == case_id, AgentResult.step == "consistency")
            .order_by(AgentResult.created_at.desc()).limit(1)).first()
        views = result.output.get("views", []) if result else []
        if not 0 <= index < len(views):
            raise AppError(ErrorCode.NOT_FOUND, "Ek kanıt görüntüsü bulunamadı.", 404)
        path = safe_file(request.app.state.settings, views[index]["overlay_uri"],
                         ("artifacts",))
        return FileResponse(path, media_type="image/png")

    @router.post("/cases", response_model=CaseOut, status_code=201)
    def create_case(body: CaseCreate, request: Request,
                    session: Session = SESSION) -> JSONResponse:
        asset = repo.get_asset(session, body.asset_id)
        research_file(request, asset.raw_uri)  # final test görüntüsünden vaka açılamaz
        title = (body.title or "").strip() or f"{asset.category} incelemesi"
        case, created = repo.create_case(session, asset.id, title, body.note,
                                         body.idempotency_key)
        payload = case_out(session, case, asset).model_dump(mode="json")
        return JSONResponse(payload, status_code=201 if created else 200)

    @router.post("/cases/{case_id}/analyze", response_model=CaseOut)
    def analyze_case(case_id: str, session: Session = SESSION) -> CaseOut:
        case = repo.get_case(session, case_id)
        if case.status in REANALYZABLE:
            repo.queue_analysis(session, case)
        return case_out(session, case, repo.get_asset(session, case.asset_id), detailed=True)

    @router.post("/cases/{case_id}/review", response_model=CaseOut)
    def review_case(case_id: str, body: ReviewIn,
                    session: Session = SESSION) -> CaseOut:
        """İnsan Onay Masası kararı. Yalnız insan incelemesi bekleyen (veya ek kanıt istenmiş)
        vakada verilebilir; karar not ve zamanla kaydedilir (DEC-005 Karar 4)."""
        case = repo.get_case(session, case_id)
        if case.status not in REVIEWABLE:
            raise AppError(ErrorCode.INVALID_SCHEMA,
                           f"Bu vaka karar beklemiyor (durum: {case.status}).", 409)
        prediction = session.scalars(select(Prediction).where(Prediction.case_id == case.id)
                                     .order_by(Prediction.created_at.desc()).limit(1)).first()
        session.add(HumanReview(id=f"rev_{uuid.uuid4().hex[:12]}", case_id=case.id,
                                prediction_id=prediction.id if prediction else None,
                                decision=body.decision, note=body.note))
        case.status = REVIEW_TO_STATUS[body.decision]
        if body.decision == "needs_evidence":  # Öncelik 6: dönüşüm altında tutarlılık
            repo.queue_evidence(session, case)
        if body.decision == "reject":  # DEC-018 §2: "aslında sağlam" → aday kuyruğu
            repo.add_bank_candidate(session, case, body.note)
        case.updated_at = func.clock_timestamp()
        repo.append_event(session, event_type="review_completed", trace_id=case.id,
                          role_id="human_review", status="completed",
                          summary=f"İnsan kararı: {REVIEW_LABELS[body.decision]}"
                                  + (f" — {body.note}" if body.note else ""))
        session.flush()
        return case_out(session, case, repo.get_asset(session, case.asset_id), detailed=True)

    @router.get("/certification")
    def certification_status(request: Request, session: Session = SESSION) -> dict:
        """Kendini Kanıtlayan Sistem (DEC-021 §B): garanti kartı."""
        settings = request.app.state.settings
        lab = certification.load_lab(settings.project_root) or {}
        production, pending = certification.production_audits(session)
        return certification.status(
            lab.get("outcomes", []), production, pending,
            alpha=lab.get("alpha", certification.ALPHA),
            delta=lab.get("delta", certification.DELTA),
            band=lab.get("rule"), audit_rate=settings.audit_rate)

    @router.get("/bank-candidates")
    def bank_candidates(session: Session = SESSION) -> list[dict]:
        """Geri besleme aday kuyruğu (DEC-018 §2)."""
        return [_candidate_out(session, c) for c in repo.list_bank_candidates(session)]

    @router.post("/bank-candidates/{candidate_id}/decision")
    def decide_candidate(candidate_id: str, body: dict, session: Session = SESSION) -> dict:
        decision = body.get("decision")
        if decision not in ("approve", "decline"):
            raise AppError(ErrorCode.INVALID_SCHEMA, "Karar 'approve' ya da 'decline' olmalı.", 422)
        candidate = repo.decide_bank_candidate(session, candidate_id, decision == "approve")
        repo.append_event(session, event_type="review_completed", trace_id=candidate.case_id,
                          role_id="human_review", status="completed",
                          summary=("Aday kuyruğu: görüntü bankaya eklenecek (onaylandı)"
                                   if decision == "approve" else
                                   "Aday kuyruğu: görüntü bankaya eklenmeyecek (geri çevrildi)"))
        session.flush()
        return _candidate_out(session, candidate)

    @router.get("/models/quality/{category}")
    def model_quality(category: str, request: Request) -> dict:
        """Kategorinin geliştirme ölçümleri (reports/dev). Final test sonucu değildir."""
        folder = request.app.state.settings.project_root / "reports" / "dev"
        found = {}
        for model in ("mobilenet", "classic"):
            path = folder / f"{category}_{model}_dev_search.json"
            if path.is_file():
                report = json.loads(path.read_text(encoding="utf-8"))
                found[model] = {"image": report["image"], "pixel": report["pixel"],
                                "partition": report["partition"], "split_id": report["split_id"],
                                "model_version": report["model_version"],
                                "measured_at": report["measured_at"]}
        if not found:
            raise AppError(ErrorCode.NOT_FOUND, f"{category} için ölçüm yok.", 404)
        return {"category": category, "models": found}

    @router.get("/cases", response_model=list[CaseOut])
    def list_cases(limit: int = Query(50, ge=1, le=200),
                   session: Session = SESSION) -> list[CaseOut]:
        cases = repo.list_cases(session, limit)
        assets = {a.id: a for a in session.scalars(
            select(Asset).where(Asset.id.in_({c.asset_id for c in cases})))}
        return [case_out(session, c, assets[c.asset_id]) for c in cases]

    @router.get("/cases/{case_id}", response_model=CaseOut)
    def get_case(case_id: str, request: Request, session: Session = SESSION) -> CaseOut:
        case = repo.get_case(session, case_id)
        return case_out(session, case, repo.get_asset(session, case.asset_id), detailed=True,
                        llm_available=request.app.state.settings.explain_llm)

    @router.post("/cases/{case_id}/explanation")
    def llm_explanation(case_id: str, request: Request, session: Session = SESSION) -> dict:
        """İsteğe bağlı LLM açıklaması (DEC-019 §3). Karar, durum ve yönlendirme değişmez."""
        if not request.app.state.settings.explain_llm:
            raise AppError(ErrorCode.INVALID_SCHEMA, "LLM açıklaması kapalı "
                           "(ADAPT_EXPLAIN_LLM=1 ile açılır).", 409)
        case = repo.get_case(session, case_id)
        out = case_out(session, case, repo.get_asset(session, case.asset_id), detailed=True)
        if out.explanation is None:
            raise AppError(ErrorCode.NOT_FOUND, "Bu vakada henüz analiz yok.", 404)
        client = getattr(request.app.state, "explain_client", None)  # testler için
        return explainer.explain(out.explanation["facts"], use_llm=True, client=client)

    return router
