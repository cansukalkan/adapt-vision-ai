"""Deney kampanyasının ajan zinciri (kural tabanlı, LLM yok).

    c_intake    Koordinatör         kampanyayı kabul eder
    c_quality   Veri Uzmanı         koşulun kalite sinyali (parlaklık, keskinlik oranı)
    c_failure   Hata Analisti       başlangıç (E0) ölçümü ve en zayıf kusur türü
    c_plan      Deney Planlayıcı    seçicinin aday sırası ve gerekçesi
    aday × N    Deney Planlayıcı → Deney Sunucusu → Denetçi (kabul kapısı)
    c_finalize  Koordinatör         sonucu toplar

Sabit adımlar ``agent_results``'a, adaylar ``campaign_candidates``'a yazılır; ikisi de
tekildir. Yarıda kalan kampanya aynı adımları tekrar yapmaz. Her adaydan önce oturum kapısı
sorulur: 55. dakika geçtiyse kampanya **duraklar** ve bir sonraki oturumda kaldığı yerden sürer.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from adapt_vision.experiments.campaign import (
    CampaignState,
    estimate_cost,
    remaining_actions,
    run_step,
    stop_reason,
)
from adapt_vision.experiments.evaluate import ModelConfig
from adapt_vision.experiments.policies import POLICIES, Catalog, order_actions
from adapt_vision.storage import campaigns_repo as repo
from adapt_vision.storage import jobs
from adapt_vision.storage.dataset_versions_repo import register_condition
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.events import append_event
from adapt_vision.storage.health_repo import latest_health
from adapt_vision.storage.models import AgentResult, Campaign, Job
from adapt_vision.storage.sessions_repo import get_status, make_gate

LEASE_SECONDS = 300
EvaluatorFactory = Callable[[str], Any]  # kategori → değerlendirici
QualityFn = Callable[[str, dict[str, Any] | None], dict[str, Any]]


class CampaignPipeline:
    def __init__(self, factory: sessionmaker[Session], catalog: Catalog,
                 evaluator_for: EvaluatorFactory, quality_for: QualityFn, worker_id: str):
        self.factory = factory
        self.catalog = catalog
        self.evaluator_for = evaluator_for
        self.quality_for = quality_for
        self.worker_id = worker_id

    # ---- yardımcılar --------------------------------------------------------------------

    def _event(self, session: Session, job: Job, campaign_id: str, **kwargs: Any) -> None:
        append_event(session, trace_id=campaign_id, run_id=job.id, **kwargs)

    def _fixed_step(self, job: Job, campaign: Campaign, step: str, role: str, title: str,
                    previous: str | None, work: Callable[[], tuple[str, dict[str, Any]]],
                    done: dict[str, dict]) -> dict[str, Any]:
        if step in done:
            return done[step]
        with session_scope(self.factory) as session:
            jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
            if previous:
                self._event(session, job, campaign.id, event_type="handoff", role_id=previous,
                            target_role_id=role, summary=f"Görev devredildi: {title}")
            self._event(session, job, campaign.id, event_type="tool_started", role_id=role,
                        status="running", summary=title, task_id=f"{job.id}:{step}")
        started = time.perf_counter()
        summary, output = work()
        with session_scope(self.factory) as session:
            jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
            session.add(AgentResult(id=f"res_{uuid.uuid4().hex[:12]}", job_id=job.id, step=step,
                                    role_id=role, status="completed",
                                    output={**output, "summary": summary},
                                    duration_ms=int((time.perf_counter() - started) * 1000)))
            self._event(session, job, campaign.id, event_type="tool_completed", role_id=role,
                        status="completed", summary=summary, task_id=f"{job.id}:{step}")
        done[step] = {**output, "summary": summary}
        return done[step]

    def _pause(self, job: Job, campaign_id: str, reason: str,
               defer_session_id: str | None = None) -> str:
        with session_scope(self.factory) as session:
            repo.update_campaign(session, campaign_id, status="paused", stop_reason=reason)
            self._event(session, job, campaign_id, event_type="campaign_paused",
                        role_id="supervisor", status="paused",
                        summary=f"Kampanya duraklatıldı: {reason}")
            jobs.release(session, job.id, self.worker_id, defer_session_id)
        return "paused"

    # ---- ana akış -----------------------------------------------------------------------

    def run(self, job: Job, should_stop: Callable[[], bool] | None = None) -> str:
        campaign_id = job.payload["campaign_id"]
        with session_scope(self.factory) as session:
            campaign = session.get(Campaign, campaign_id)
            done = {r.step: dict(r.output) for r in session.scalars(
                select(AgentResult).where(AgentResult.job_id == job.id))}
            repo.update_campaign(session, campaign_id, status="running")
            session.expunge(campaign)
        catalog = self.catalog
        spec = catalog.conditions[campaign.condition]["transform"]
        evaluator = self.evaluator_for(campaign.category)
        label = f"{POLICIES[campaign.policy]} · {campaign.condition} · seed {campaign.seed}"

        self._fixed_step(job, campaign, "c_intake", "supervisor", "Deney kampanyası kabul ediliyor",
                         None, lambda: (f"Kampanya kabul edildi: {label}",
                                        {"policy": campaign.policy, "llm_used": False}), done)
        quality = self._fixed_step(
            job, campaign, "c_quality", "data_reliability", "Koşulun kalite sinyali ölçülüyor",
            "supervisor", lambda: self._quality(campaign.category, spec, campaign.condition), done)

        def failure() -> tuple[str, dict[str, Any]]:
            base = ModelConfig.from_dict(catalog.baseline)
            target = evaluator.evaluate(base, campaign.condition)
            clean = target if campaign.condition == "clean" else evaluator.evaluate(base, "clean")
            profile = {d: v["auroc"] for d, v in target.get("by_defect_type", {}).items()
                       if v["auroc"] is not None}
            weakest = min(profile, key=profile.get) if profile else None
            summary = (f"Başlangıç AUROC ({campaign.condition}) {target['auroc']:.3f}, temiz "
                       f"{clean['auroc']:.3f}" + (f"; en zayıf kusur türü {weakest} "
                                                  f"({profile[weakest]:.3f})" if weakest else ""))
            return summary, {"target_auroc": target["auroc"], "clean_auroc": clean["auroc"],
                             "profile": profile, "weakest": weakest,
                             "cost": {"target": target["cost"], "clean": clean["cost"]}}

        baseline = self._fixed_step(job, campaign, "c_failure", "failure_analyst",
                                    "Başlangıç modeli ölçülüyor, hata profili çıkarılıyor",
                                    "data_reliability", failure, done)

        def plan() -> tuple[str, dict[str, Any]]:
            order, reasons = order_actions(campaign.policy, catalog, campaign.seed, quality)
            limit = int(catalog.budget["max_candidates"])
            names = ", ".join(catalog.action(a).label_tr for a in order[:limit])
            return (f"Aday sırası: {names}",
                    {"order": order, "reasons": reasons,
                     "not_called": [{"action_id": a, "reason": "Aday sınırı (4) dışında kaldı."}
                                    for a in order[limit:]]})

        planned = self._fixed_step(job, campaign, "c_plan", "experiment_planner",
                                   "Seçicinin aday sırası hazırlanıyor", "failure_analyst",
                                   plan, done)
        order = planned["order"]
        with session_scope(self.factory) as session:
            repo.update_campaign(session, campaign_id, plan=order)
            rows = repo.candidates(session, campaign_id)
        state = CampaignState(campaign.condition, ModelConfig.from_dict(catalog.baseline),
                              baseline["target_auroc"], baseline["clean_auroc"])
        for outcome in repo.as_outcomes(rows):  # kaldığı yerden devam: durumu yeniden kur
            state.history.append(outcome)
            state.spent_wall += outcome.cost.get("wall_seconds", 0.0)
            if outcome.decision == "accepted":
                state.incumbent = ModelConfig.from_dict(outcome.config)
                state.incumbent_auroc, state.incumbent_clean = outcome.auroc, outcome.clean_auroc

        # Kapı, kampanyanın açıldığı oturuma değil ŞU AN açık oturuma bakar: önceki oturumda
        # duraklayan kampanya yeni oturumda kaldığı yerden sürer.
        with session_scope(self.factory) as session:
            current = get_status(session)
            if current is not None and current.session_id != campaign.session_id:
                repo.update_campaign(session, campaign_id, session_id=current.session_id)
        if current is None:
            return self._pause(job, campaign_id, "Açık çalışma oturumu yok.")
        gate = make_gate(self.factory, current.session_id)
        reason = None
        while True:
            remaining = remaining_actions(order, state)
            reason = stop_reason(state, remaining, catalog)
            if reason:
                break
            action = catalog.action(remaining[0])
            estimate = estimate_cost(action, state, catalog)
            if should_stop and should_stop():
                return self._pause(job, campaign_id, "Ajan süreci kapatıldı.")
            if gate is not None:
                allowed, why = gate(estimate)
                if not allowed:
                    return self._pause(job, campaign_id, why, current.session_id)
            step = len(state.history) + 1
            with session_scope(self.factory) as session:
                jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
                self._event(session, job, campaign_id, event_type="tool_started",
                            role_id="experiment_planner", status="running",
                            summary=f"Aday {step}: {action.label_tr}")
                self._event(session, job, campaign_id, event_type="handoff",
                            role_id="experiment_planner", target_role_id="experiment_runner",
                            summary=f"Deney sunucuya gönderildi: {action.label_tr}")
                self._event(session, job, campaign_id, event_type="tool_started",
                            role_id="experiment_runner", status="running",
                            summary=f"Deney çalışıyor: {action.label_tr} "
                                    f"(tahmin ≤ {estimate:.0f} sn)")
            outcome = run_step(state, action, evaluator, catalog)
            verdict = {"accepted": "KABUL", "rejected": "RET", "failed": "HATA",
                       "skipped": "ATLANDI"}[outcome.decision]
            with session_scope(self.factory) as session:
                jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
                repo.record_candidate(session, campaign_id, outcome)
                result = (f"AUROC {outcome.auroc:.3f}" if outcome.auroc is not None
                          else outcome.reason)
                self._event(session, job, campaign_id,
                            event_type="tool_failed" if outcome.decision == "failed"
                            else "tool_completed", role_id="experiment_runner",
                            status="failed" if outcome.decision == "failed" else "completed",
                            summary=f"{action.label_tr}: {result}",
                            cost_delta={k: v for k, v in outcome.cost.items()})
                self._event(session, job, campaign_id, event_type="handoff",
                            role_id="experiment_runner", target_role_id="validator",
                            summary="Sonuç kabul kapısına gönderildi")
                self._event(session, job, campaign_id, event_type="tool_completed",
                            role_id="validator", status="completed",
                            summary=f"{verdict}: {outcome.reason}")
                self._event(session, job, campaign_id, event_type="tool_completed",
                            role_id="experiment_planner", status="completed",
                            summary=f"Aday {step} değerlendirildi: {verdict}")
                repo.update_campaign(session, campaign_id,
                                     incumbent={"config": state.incumbent.to_dict(),
                                                "auroc": state.incumbent_auroc,
                                                "clean_auroc": state.incumbent_clean},
                                     spent={"wall_seconds": round(state.spent_wall, 2)})
            if outcome.decision == "skipped":
                reason = outcome.reason
                break

        accepted = [o for o in state.history if o.decision == "accepted"]

        def finalize() -> tuple[str, dict[str, Any]]:
            gain = state.incumbent_auroc - baseline["target_auroc"]
            return (f"Kampanya bitti: {len(state.history)} aday, {len(accepted)} kabul; "
                    f"AUROC {baseline['target_auroc']:.3f} → {state.incumbent_auroc:.3f} "
                    f"({gain:+.3f}). Durma: {reason}",
                    {"stop_reason": reason, "gain": gain})

        self._fixed_step(job, campaign, "c_finalize", "supervisor", "Kampanya sonucu toplanıyor",
                         "validator", finalize, done)
        with session_scope(self.factory) as session:
            repo.update_campaign(session, campaign_id, status="completed", stop_reason=reason,
                                 incumbent={"config": state.incumbent.to_dict(),
                                            "auroc": state.incumbent_auroc,
                                            "clean_auroc": state.incumbent_clean},
                                 spent={"wall_seconds": round(state.spent_wall, 2)})
            jobs.finish(session, job.id, self.worker_id, "completed")
        return "completed"

    def _quality(self, category: str, spec: dict[str, Any] | None,
                 condition: str = "") -> tuple[str, dict[str, Any]]:
        signal = self.quality_for(category, spec)
        with session_scope(self.factory) as session:
            run, _ = latest_health(session, category)
            if run is not None and condition:
                version = register_condition(session, category=category, condition=condition,
                                             transform=spec, split_sha256=run.split_sha256)
                signal = {**signal, "dataset_version_id": version.id}
        return (f"Parlaklık oranı {signal['brightness_ratio']:.2f}, keskinlik oranı "
                f"{signal['sharpness_ratio']:.2f} (temiz eğitim referansına göre)", signal)
