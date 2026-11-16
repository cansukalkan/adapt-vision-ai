"""Deney kampanyasının ajan zinciri (kural tabanlı, LLM yok).

    c_intake    Kampanya Yöneticisi  kampanyayı kabul eder
    c_quality   Koşul Tasarımcısı    koşulun kalite sinyali (parlaklık, keskinlik oranı)
    c_lineage   Lineage Kayıtçısı    koşulun veri sürümü kaydı
    c_failure   Hata Analisti        başlangıç (E0) ölçümü ve en zayıf kusur türü
    c_plan      Seçici Uzmanı        seçicinin (B0/B1/B6) aday sırası ve gerekçesi
    aday × N    Deney Planlayıcı → Maliyet Tahmincisi → Oturum Yöneticisi → Deney Sunucusu
                → Kabul Hakemi (kabul kapısı) → Bütçe Sorumlusu
    c_finalize  Raporlayıcı          sonucu toplar (DEC-006)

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
from adapt_vision.experiments.selector import DBADE_POLICIES, SelectionContext, select_next
from adapt_vision.storage import campaigns_repo as repo
from adapt_vision.storage import jobs
from adapt_vision.storage.dataset_versions_repo import register_condition
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.events import append_event
from adapt_vision.storage.health_repo import latest_health
from adapt_vision.storage.models import AgentResult, Campaign, Job
from adapt_vision.storage.sessions_repo import get_status, make_gate

LEASE_SECONDS = 300
EvaluatorFactory = Callable[[str, int], Any]  # (kategori, seed) → değerlendirici
QualityFn = Callable[[str, dict[str, Any] | None, int], dict[str, Any]]
ContextFn = Callable[[dict[str, Any]], SelectionContext]  # kalite sinyali → D-BADE bağlamı


class CampaignPipeline:
    def __init__(self, factory: sessionmaker[Session], catalog: Catalog,
                 evaluator_for: EvaluatorFactory, quality_for: QualityFn, worker_id: str,
                 context_for: ContextFn | None = None):
        self.factory = factory
        self.context_for = context_for or (lambda signal: SelectionContext(signal=signal))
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
        evaluator = self.evaluator_for(campaign.category, campaign.seed)
        label = f"{POLICIES[campaign.policy]} · {campaign.condition} · seed {campaign.seed}"

        self._fixed_step(job, campaign, "c_intake", "campaign_manager",
                         "Deney kampanyası kabul ediliyor", None,
                         lambda: (f"Kampanya kabul edildi: {label}",
                                  {"policy": campaign.policy, "llm_used": False}), done)
        quality = self._fixed_step(
            job, campaign, "c_quality", "condition_designer", "Koşulun kalite sinyali ölçülüyor",
            "campaign_manager", lambda: self._quality(campaign.category, spec, campaign.seed),
            done)
        self._fixed_step(job, campaign, "c_lineage", "lineage_keeper",
                         "Koşulun veri sürümü kaydediliyor", "condition_designer",
                         lambda: self._lineage(campaign.category, campaign.condition, spec), done)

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
                                    "lineage_keeper", failure, done)

        def plan() -> tuple[str, dict[str, Any]]:
            order, reasons = order_actions(campaign.policy, catalog, campaign.seed, quality)
            limit = int(catalog.budget["max_candidates"])
            names = ", ".join(catalog.action(a).label_tr for a in order[:limit])
            return (f"Aday sırası: {names}",
                    {"order": order, "reasons": reasons,
                     "not_called": [{"action_id": a, "reason": "Aday sınırı (4) dışında kaldı."}
                                    for a in order[limit:]]})

        planned = self._fixed_step(job, campaign, "c_plan", "policy_selector",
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
            state.spent_nominal += outcome.cost.get("nominal_seconds", 0.0)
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
        context = self.context_for(quality)
        reason = None
        while True:
            remaining = remaining_actions(order, state)
            reason = stop_reason(state, remaining, catalog)
            if reason:
                break
            if should_stop and should_stop():
                return self._pause(job, campaign_id, "Ajan süreci kapatıldı.")
            decision = select_next(campaign.policy, order, state, catalog, evaluator, context)
            adaptive = campaign.policy in DBADE_POLICIES
            if decision.action_id is None:  # dur: geçerli bir karar (DEC-007)
                with session_scope(self.factory) as session:
                    self._event(session, job, campaign_id, event_type="tool_completed",
                                role_id="dbade_decision" if adaptive else "experiment_planner",
                                status="completed", summary=decision.reason)
                    repo.update_campaign(session, campaign_id,
                                         spent={**self._spent(state),
                                                "final_decision": decision.to_dict()})
                reason = decision.reason
                break
            action = catalog.action(decision.action_id)
            step = len(state.history) + 1
            with session_scope(self.factory) as session:
                jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
                self._event(session, job, campaign_id, event_type="tool_started",
                            role_id="experiment_planner", status="running",
                            summary=f"Aday {step} için {len(decision.table)} öneri hazırlandı")
                if adaptive:  # Deney Planlayıcı önerir, D-BADE Karar Uzmanı skorlar ve seçer
                    self._handoff(session, job, campaign_id, "experiment_planner",
                                  "dbade_decision", "Adaylar skorlanıyor")
                    self._event(session, job, campaign_id, event_type="tool_completed",
                                role_id="dbade_decision", status="completed",
                                summary=f"Seçildi → {decision.reason}")
                    self._handoff(session, job, campaign_id, "dbade_decision",
                                  "cost_estimator", "Süre tahmini istendi")
                else:
                    self._handoff(session, job, campaign_id, "experiment_planner",
                                  "cost_estimator", "Süre tahmini istendi")
            estimate = estimate_cost(action, state, catalog)
            with session_scope(self.factory) as session:
                self._event(session, job, campaign_id, event_type="tool_completed",
                            role_id="cost_estimator", status="completed",
                            summary=f"{action.label_tr}: tahmini ≤ {estimate:.0f} sn",
                            cost_delta={"estimate_seconds": round(estimate, 1)})
                self._handoff(session, job, campaign_id, "cost_estimator", "session_manager",
                              "Oturum kapısına soruldu")
            allowed, why = gate(estimate)
            with session_scope(self.factory) as session:
                self._event(session, job, campaign_id, event_type="tool_completed",
                            role_id="session_manager",
                            status="completed" if allowed else "paused",
                            summary=("Oturumda yer var: " if allowed else "Ertelendi: ") + why)
            if not allowed:
                return self._pause(job, campaign_id, why, current.session_id)
            with session_scope(self.factory) as session:
                self._handoff(session, job, campaign_id, "session_manager", "experiment_runner",
                              f"Deney sunucuya gönderildi: {action.label_tr}")
                self._event(session, job, campaign_id, event_type="tool_started",
                            role_id="experiment_runner", status="running",
                            summary=f"Deney çalışıyor: {action.label_tr} "
                                    f"(tahmin ≤ {estimate:.0f} sn)")
            outcome = run_step(state, action, evaluator, catalog)
            outcome.cost["decision"] = decision.to_dict()  # karar izi adayla birlikte saklanır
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
                self._handoff(session, job, campaign_id, "experiment_runner",
                              "acceptance_judge", "Sonuç kabul kapısına gönderildi")
                self._event(session, job, campaign_id, event_type="tool_completed",
                            role_id="acceptance_judge", status="completed",
                            summary=f"{verdict}: {outcome.reason}")
                self._handoff(session, job, campaign_id, "acceptance_judge", "budget_keeper",
                              "Bütçe güncellendi")
                limit = int(catalog.budget["max_candidates"])
                self._event(session, job, campaign_id, event_type="tool_completed",
                            role_id="budget_keeper", status="completed",
                            summary=f"Harcanan {state.spent_wall:.0f}/"
                                    f"{catalog.budget['wall_seconds']:.0f} sn · aday "
                                    f"{len(state.history)}/{limit}")
                self._event(session, job, campaign_id, event_type="tool_completed",
                            role_id="experiment_planner", status="completed",
                            summary=f"Aday {step} değerlendirildi: {verdict}")
                repo.update_campaign(session, campaign_id,
                                     incumbent={"config": state.incumbent.to_dict(),
                                                "auroc": state.incumbent_auroc,
                                                "clean_auroc": state.incumbent_clean},
                                     spent=self._spent(state))
            if outcome.decision == "skipped":
                reason = outcome.reason
                break

        accepted = [o for o in state.history if o.decision == "accepted"]
        with session_scope(self.factory) as session:
            final = (session.get(Campaign, campaign_id).spent or {}).get("final_decision")

        def finalize() -> tuple[str, dict[str, Any]]:
            gain = state.incumbent_auroc - baseline["target_auroc"]
            return (f"Kampanya bitti: {len(state.history)} aday, {len(accepted)} kabul; "
                    f"AUROC {baseline['target_auroc']:.3f} → {state.incumbent_auroc:.3f} "
                    f"({gain:+.3f}). Durma: {reason}",
                    {"stop_reason": reason, "gain": gain})

        self._fixed_step(job, campaign, "c_finalize", "reporter", "Kampanya sonucu toplanıyor",
                         "budget_keeper", finalize, done)
        with session_scope(self.factory) as session:
            repo.update_campaign(session, campaign_id, status="completed", stop_reason=reason,
                                 incumbent={"config": state.incumbent.to_dict(),
                                            "auroc": state.incumbent_auroc,
                                            "clean_auroc": state.incumbent_clean},
                                 spent={**self._spent(state), **({"final_decision": final}
                                                                 if final else {})})
            jobs.finish(session, job.id, self.worker_id, "completed")
        return "completed"

    def _lineage(self, category: str, condition: str,
                 spec: dict[str, Any] | None) -> tuple[str, dict[str, Any]]:
        with session_scope(self.factory) as session:
            run, _ = latest_health(session, category)
            if run is None:
                return "Veri sağlığı taraması yok; sürüm kaydı yazılmadı.", {}
            version = register_condition(session, category=category, condition=condition,
                                         transform=spec, split_sha256=run.split_sha256)
            return (f"Veri sürümü {version.kind} ({version.id}) · kaynak split "
                    f"{run.split_sha256[:12]}…", {"dataset_version_id": version.id,
                                                  "parent_id": version.parent_id})

    @staticmethod
    def _spent(state: CampaignState) -> dict[str, Any]:
        return {"wall_seconds": round(state.spent_wall, 2),
                "nominal_seconds": round(state.spent_nominal, 3)}

    def _handoff(self, session: Session, job: Job, campaign_id: str, source: str, target: str,
                 summary: str) -> None:
        self._event(session, job, campaign_id, event_type="handoff", role_id=source,
                    target_role_id=target, summary=summary)
        self._event(session, job, campaign_id, event_type="tool_started", role_id=target,
                    status="running", summary=summary)

    def _quality(self, category: str, spec: dict[str, Any] | None,
                 seed: int) -> tuple[str, dict[str, Any]]:
        signal = self.quality_for(category, spec, seed)
        return (f"Parlaklık oranı {signal['brightness_ratio']:.2f}, keskinlik oranı "
                f"{signal['sharpness_ratio']:.2f} (temiz eğitim referansına göre)", signal)
