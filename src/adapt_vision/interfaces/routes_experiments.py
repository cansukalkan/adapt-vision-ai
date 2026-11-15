"""Deneyler uçları: veri sağlığı, 60 dakikalık oturum ve deney kampanyaları.

Tarayıcı kampanyayı yalnız sıraya alır; çalıştıran ajan sürecidir (worker). Kampanya açmanın
ön koşulları (veri sağlığı kapısı, açık oturum) ``campaigns_repo.create_campaign`` içindedir;
arayüz bunları atlayamaz.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.experiments.policies import POLICIES, load_catalog
from adapt_vision.interfaces.deps import get_session
from adapt_vision.storage import campaigns_repo, sessions_repo
from adapt_vision.storage.health_repo import latest_health
from adapt_vision.storage.models import AgentResult, Campaign

ISSUE_LIST_LIMIT = 100
CATEGORIES = ("capsule", "tile", "zipper")
STEP_ORDER = ("c_intake", "c_quality", "c_failure", "c_plan", "c_finalize")


class SessionStart(BaseModel):
    note: str | None = Field(default=None, max_length=200)


class CampaignCreate(BaseModel):
    policy: str = Field(pattern="^(fixed|random|rule)$")
    condition: str = Field(max_length=32)
    seed: int = Field(default=0, ge=0, le=10_000)
    category: str = Field(default="capsule", max_length=64)


def _catalog_view() -> dict[str, Any]:
    catalog = load_catalog()
    return {
        "catalog_id": catalog.catalog_id,
        "policies": [{"id": k, "label": v} for k, v in POLICIES.items()],
        "conditions": [{"id": k, **v} for k, v in catalog.conditions.items()],
        "actions": [{"id": a.action_id, "label": a.label_tr, "family": a.family}
                    for a in catalog.actions],
        "guardrails": catalog.guardrails, "budget": catalog.budget,
        "categories": list(CATEGORIES),
    }


def _steps(session: Session, campaign: Campaign) -> dict[str, Any]:
    if not campaign.job_id:
        return {}
    rows = session.scalars(select(AgentResult).where(AgentResult.job_id == campaign.job_id)
                           .order_by(AgentResult.created_at))
    return {r.step: {"role_id": r.role_id, "status": r.status, "output": r.output,
                     "duration_ms": r.duration_ms} for r in rows}


def _campaign_out(session: Session, campaign: Campaign, detailed: bool) -> dict[str, Any]:
    steps = _steps(session, campaign)
    baseline = steps.get("c_failure", {}).get("output", {})
    rows = campaigns_repo.candidates(session, campaign.id)
    data: dict[str, Any] = {
        "id": campaign.id, "policy": campaign.policy,
        "policy_label": POLICIES.get(campaign.policy, campaign.policy),
        "category": campaign.category, "condition": campaign.condition, "seed": campaign.seed,
        "status": campaign.status, "session_id": campaign.session_id,
        "baseline_auroc": baseline.get("target_auroc"),
        "baseline_clean_auroc": baseline.get("clean_auroc"),
        "incumbent_auroc": campaign.incumbent.get("auroc"),
        "incumbent_clean_auroc": campaign.incumbent.get("clean_auroc"),
        "accepted": sum(1 for r in rows if r.decision == "accepted"),
        "candidate_count": len(rows), "spent": campaign.spent,
        "stop_reason": campaign.stop_reason,
        "created_at": campaign.created_at.isoformat(),
        "updated_at": campaign.updated_at.isoformat(),
    }
    if detailed:
        catalog = load_catalog()
        labels = {a.action_id: a.label_tr for a in catalog.actions}
        data["incumbent_config"] = campaign.incumbent.get("config")
        data["plan"] = [{"action_id": a, "label": labels.get(a, a)} for a in campaign.plan]
        data["steps"] = [{"step": s, **steps[s]} for s in STEP_ORDER if s in steps]
        data["candidates"] = [{
            "step_index": r.step_index, "action_id": r.action_id,
            "label": labels.get(r.action_id, r.action_id), "family": r.family,
            "decision": r.decision, "auroc": r.auroc, "clean_auroc": r.clean_auroc,
            "delta": r.delta, "reason": r.reason,
            "wall_seconds": r.cost.get("wall_seconds"),
            "cpu_seconds": r.cost.get("cpu_seconds"),
            "estimate_seconds": r.cost.get("estimate_seconds"),
        } for r in rows]
    return data


def build_experiment_router() -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/experiments/catalog")
    def experiment_catalog() -> dict[str, Any]:
        return _catalog_view()

    @router.get("/data-health")
    def data_health(session: Session = Depends(get_session)) -> dict[str, Any]:
        """Her kategorinin son veri sağlığı taraması (özet + sorunlar; liste sınırlı)."""
        reports = []
        for category in CATEGORIES:
            run, issues = latest_health(session, category)
            if run is None:
                reports.append({"category": category, "run_id": None})
                continue
            by_type = Counter(i.issue_type for i in issues)
            ordered = sorted(issues, key=lambda i: ({"blocking": 0, "warning": 1}.get(
                i.severity, 2), i.issue_type, i.image_path))
            summary = dict(run.summary)
            near = dict(summary.get("near_duplicate") or {})
            near["closest_pairs"] = (near.get("closest_pairs") or [])[:8]
            summary["near_duplicate"] = near
            reports.append({
                "category": category, "run_id": run.id, "rules_version": run.rules_version,
                "split_sha256": run.split_sha256, "created_at": run.created_at.isoformat(),
                "summary": summary, "issue_counts": dict(by_type),
                "quarantined": sum(1 for i in issues if i.disposition == "quarantined"),
                "issues": [{"image_path": i.image_path, "partition": i.partition,
                            "issue_type": i.issue_type, "severity": i.severity,
                            "disposition": i.disposition, "measurement": i.measurement}
                           for i in ordered[:ISSUE_LIST_LIMIT]],
                "issues_truncated": len(issues) > ISSUE_LIST_LIMIT,
            })
        return {"reports": reports}

    @router.get("/sessions/current")
    def session_current(session: Session = Depends(get_session)) -> dict[str, Any]:
        status = sessions_repo.get_status(session)
        return {"session": status.to_dict() if status else None}

    @router.post("/sessions", status_code=201)
    def session_start(body: SessionStart, session: Session = Depends(get_session)) -> dict:
        return {"session": sessions_repo.start_session(session, body.note).to_dict()}

    @router.post("/sessions/current/{action}")
    def session_action(action: str, session: Session = Depends(get_session)) -> dict[str, Any]:
        handlers = {"pause": sessions_repo.pause_session, "resume": sessions_repo.resume_session,
                    "close": sessions_repo.close_session}
        if action not in handlers:
            raise AppError(ErrorCode.INVALID_SCHEMA, f"Bilinmeyen oturum işlemi: {action}", 422)
        current = sessions_repo.open_session(session)
        if current is None:
            raise AppError(ErrorCode.NOT_FOUND, "Açık oturum yok.", 404)
        return {"session": handlers[action](session, current.id).to_dict()}

    @router.get("/campaigns")
    def campaign_list(limit: int = Query(50, ge=1, le=200),
                      session: Session = Depends(get_session)) -> dict[str, Any]:
        return {"campaigns": [_campaign_out(session, c, False)
                              for c in campaigns_repo.list_campaigns(session, limit)]}

    @router.post("/campaigns", status_code=201)
    def campaign_create(body: CampaignCreate,
                        session: Session = Depends(get_session)) -> dict[str, Any]:
        campaign = campaigns_repo.create_campaign(
            session, policy=body.policy, category=body.category, condition=body.condition,
            seed=body.seed, catalog=load_catalog())
        return {"campaign": _campaign_out(session, campaign, True)}

    @router.get("/campaigns/{campaign_id}")
    def campaign_detail(campaign_id: str,
                        session: Session = Depends(get_session)) -> dict[str, Any]:
        campaign = session.get(Campaign, campaign_id)
        if campaign is None:
            raise AppError(ErrorCode.NOT_FOUND, f"Kampanya bulunamadı: {campaign_id}", 404)
        return {"campaign": _campaign_out(session, campaign, True)}

    return router
