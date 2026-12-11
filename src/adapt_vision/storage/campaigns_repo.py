"""Deney kampanyalarının kaydı.

Kampanya açmanın iki ön koşulu vardır:
1. Kategorinin son veri sağlığı taramasında engelleyici sorun olmamalı (needs §11.1
   "zorunlu bütünlük kapısı bütün yöntemler için ortaktır").
2. Açık ve yeni iş başlatabilen bir çalışma oturumu olmalı (60 dakika kuralı).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.experiments.campaign import CandidateOutcome
from adapt_vision.experiments.policies import POLICIES, Catalog, load_catalog
from adapt_vision.storage import jobs
from adapt_vision.storage.events import append_event
from adapt_vision.storage.health_repo import latest_health
from adapt_vision.storage.models import AgentResult, Campaign, CampaignCandidate
from adapt_vision.storage.sessions_repo import get_status

CAMPAIGN_JOB = "experiment_campaign"
STEP_ORDER = ("c_intake", "c_quality", "c_lineage", "c_failure", "c_plan", "c_finalize")


def find_protocol_campaign(session: Session, protocol_id: str, policy: str, condition: str,
                           seed: int, category: str | None = None) -> Campaign | None:
    query = select(Campaign).where(
        Campaign.protocol_id == protocol_id, Campaign.policy == policy,
        Campaign.condition == condition, Campaign.seed == seed)
    if category is not None:
        query = query.where(Campaign.category == category)
    return session.scalars(query.order_by(Campaign.created_at.desc()).limit(1)).first()


def create_campaign(session: Session, *, policy: str, category: str, condition: str,
                    seed: int, catalog: Catalog, protocol_id: str | None = None) -> Campaign:
    if policy not in POLICIES:
        raise AppError(ErrorCode.INVALID_SCHEMA, f"Bilinmeyen seçici: {policy}", 422)
    if condition not in catalog.conditions:
        raise AppError(ErrorCode.INVALID_SCHEMA, f"Bilinmeyen koşul: {condition}", 422)
    run, _ = latest_health(session, category)
    if run is None:
        raise AppError(ErrorCode.QUALITY_BLOCKED,
                       f"{category} için veri sağlığı taraması yok ('adapt data health').", 409)
    if not run.summary.get("experiments_allowed", False):
        raise AppError(ErrorCode.QUALITY_BLOCKED,
                       f"{category} veri sağlığında engelleyici sorun var; deney başlatılamaz.",
                       409)
    status = get_status(session)
    if status is None or not status.can_start_new_work:
        raise AppError(ErrorCode.SESSION_REQUIRED,
                       "Deney için açık bir çalışma oturumu gerekir (55. dakikadan önce).", 409)
    campaign = Campaign(id=f"camp_{uuid.uuid4().hex[:10]}", policy=policy, category=category,
                        condition=condition, seed=seed, catalog_id=catalog.catalog_id,
                        session_id=status.session_id, status="queued",
                        protocol_id=protocol_id,
                        baseline=catalog.baseline)
    session.add(campaign)
    session.flush()
    job, _ = jobs.enqueue(session, CAMPAIGN_JOB, None, {"campaign_id": campaign.id},
                          dedupe_key=f"{CAMPAIGN_JOB}:{campaign.id}")
    campaign.job_id = job.id
    append_event(session, event_type="campaign_queued", trace_id=campaign.id, status="queued",
                 summary=f"Deney kampanyası sıraya alındı: {POLICIES[policy]} · {condition}",
                 run_id=job.id)
    session.flush()
    return campaign


def record_candidate(session: Session, campaign_id: str, outcome: CandidateOutcome) -> None:
    session.add(CampaignCandidate(
        id=f"cand_{uuid.uuid4().hex[:10]}", campaign_id=campaign_id,
        step_index=outcome.step_index, action_id=outcome.action_id, family=outcome.family,
        decision=outcome.decision, auroc=outcome.auroc, clean_auroc=outcome.clean_auroc,
        delta=outcome.delta, cost={**outcome.cost, "config": outcome.config},
        reason=outcome.reason))
    session.flush()


def candidates(session: Session, campaign_id: str) -> list[CampaignCandidate]:
    return list(session.scalars(select(CampaignCandidate)
                                .where(CampaignCandidate.campaign_id == campaign_id)
                                .order_by(CampaignCandidate.step_index)))


def as_outcomes(rows: list[CampaignCandidate]) -> list[CandidateOutcome]:
    return [CandidateOutcome(r.step_index, r.action_id, r.family, r.decision, r.auroc,
                             r.clean_auroc, r.delta,
                             {k: v for k, v in r.cost.items() if k != "config"}, r.reason,
                             r.cost.get("config", {})) for r in rows]


def update_campaign(session: Session, campaign_id: str, **fields: Any) -> Campaign:
    campaign = session.get(Campaign, campaign_id)
    for key, value in fields.items():
        setattr(campaign, key, value)
    campaign.updated_at = func.clock_timestamp()
    session.flush()
    return campaign


def list_campaigns(session: Session, limit: int = 50) -> list[Campaign]:
    return list(session.scalars(select(Campaign).order_by(Campaign.created_at.desc())
                                .limit(limit)))


def _steps(session: Session, campaign: Campaign) -> dict[str, Any]:
    if not campaign.job_id:
        return {}
    rows = session.scalars(select(AgentResult).where(AgentResult.job_id == campaign.job_id)
                           .order_by(AgentResult.created_at))
    return {r.step: {"role_id": r.role_id, "status": r.status, "output": r.output,
                     "duration_ms": r.duration_ms} for r in rows}


def campaign_view(session: Session, campaign: Campaign, detailed: bool) -> dict[str, Any]:
    """Arayüz ve raporlar için kampanya özeti; ``detailed`` adayları ve ajan adımlarını ekler."""
    steps = _steps(session, campaign)
    baseline = steps.get("c_failure", {}).get("output", {})
    rows = candidates(session, campaign.id)
    data: dict[str, Any] = {
        "id": campaign.id, "policy": campaign.policy,
        "policy_label": POLICIES.get(campaign.policy, campaign.policy),
        "category": campaign.category, "condition": campaign.condition, "seed": campaign.seed,
        "status": campaign.status, "session_id": campaign.session_id,
        "protocol_id": campaign.protocol_id,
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
        labels = {a.action_id: a.label_tr for a in load_catalog().actions}
        data["incumbent_config"] = campaign.incumbent.get("config")
        data["final_decision"] = (campaign.spent or {}).get("final_decision")
        data["plan"] = [{"action_id": a, "label": labels.get(a, a)} for a in campaign.plan]
        data["steps"] = [{"step": s, **steps[s]} for s in STEP_ORDER if s in steps]
        data["candidates"] = [{
            "step_index": r.step_index, "action_id": r.action_id,
            "label": labels.get(r.action_id, r.action_id), "family": r.family,
            "decision": r.decision, "auroc": r.auroc, "clean_auroc": r.clean_auroc,
            "delta": r.delta, "reason": r.reason,
            "nominal_seconds": r.cost.get("nominal_seconds"),
            "decision_trace": r.cost.get("decision"),
            "wall_seconds": r.cost.get("wall_seconds"),
            "cpu_seconds": r.cost.get("cpu_seconds"),
            "estimate_seconds": r.cost.get("estimate_seconds"),
        } for r in rows]
    return data
