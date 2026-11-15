"""Koordinatörün vaka zinciri (kural tabanlı durum makinesi; LLM yok).

Adımlar (spec §4)::

    intake    Koordinatör      vakayı kabul eder, rota kararı verir
    data      Veri Uzmanı      bütünlük ve kalite kontrolleri
    vision    Görsel Analist   skor ve ısı haritası
    validate  Denetçi          şema ve iddia sınırı denetimi
    finalize  Koordinatör      sonucu toplar, İnsan Onay Masası'na gönderir

Her adımın sonucu ``agent_results`` tablosuna, olaylarıyla ve vaka durumuyla **aynı
transaction'da** yazılır. İş yarıda kalıp yeniden başlarsa tamamlanmış adımlar atlanır.
Ofisteki her hareket bu olaylardan gelir.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from adapt_vision.agents.data_checks import check_asset
from adapt_vision.agents.tools import ToolResult
from adapt_vision.agents.validator import validate_result
from adapt_vision.storage import jobs
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.events import append_event
from adapt_vision.storage.models import AgentResult, Asset, Case, Job, Prediction

STEPS = ("intake", "data", "vision", "validate", "finalize")
STEP_ROLES = {
    "intake": "supervisor",
    "data": "data_reliability",
    "vision": "vision_analyst",
    "validate": "validator",
    "finalize": "supervisor",
}
STEP_TITLES = {
    "intake": "Vaka kabul ediliyor ve rota belirleniyor",
    "data": "Dosya bütünlüğü ve görüntü kalitesi kontrol ediliyor",
    "vision": "Özellik çıkarımı ve patch-NN karşılaştırması",
    "validate": "Sonucun şeması ve iddia sınırları denetleniyor",
    "finalize": "Sonuç toplanıyor",
}
NOT_CALLED = [
    {"role_id": "failure_analyst",
     "reason": "Tek vaka muayenesinde geliştirme hata profili yok; Hata Analisti çağrılmadı."},
    {"role_id": "experiment_planner",
     "reason": "Bu bir muayene vakası, deney kampanyası değil; deney planlanmadı."},
    {"role_id": "dbade_decision",
     "reason": "Deney seçimi gerekmiyor; D-BADE çağrılmadı (deney konsolu Sprint 5)."},
    {"role_id": "experiment_runner",
     "reason": "Çalıştırılacak onaylı deney yok."},
    {"role_id": "evidence_researcher",
     "reason": "Onaylı teknik belge koleksiyonu henüz yok; kaynak uydurulmaz. Rapor "
               "'yetersiz kanıt' notu taşır."},
    {"role_id": "maintenance_advisor",
     "reason": "Doğrulanmış kanıt olmadan bakım önerisi üretilmez."},
]
LEASE_SECONDS = 120

VisionTool = Callable[[Path, str, Callable[[int, int], None]], dict[str, Any]]


class _Stop(Exception):
    def __init__(self, outcome: str):
        self.outcome = outcome


class CasePipeline:
    def __init__(self, session_factory: sessionmaker[Session], project_root: Path,
                 vision_tool: VisionTool, worker_id: str):
        self.factory = session_factory
        self.root = project_root
        self.vision_tool = vision_tool
        self.worker_id = worker_id

    # ---- yardımcılar --------------------------------------------------------------------

    def _done_steps(self, session: Session, job_id: str) -> dict[str, AgentResult]:
        rows = session.scalars(select(AgentResult).where(AgentResult.job_id == job_id))
        return {r.step: r for r in rows}

    def _record(self, session: Session, job: Job, step: str, status: str,
                output: dict[str, Any], started: float) -> None:
        session.add(AgentResult(
            id=f"res_{uuid.uuid4().hex[:12]}", job_id=job.id, case_id=job.case_id, step=step,
            role_id=STEP_ROLES[step], status=status, output=output,
            duration_ms=int((time.perf_counter() - started) * 1000),
        ))
        session.flush()

    def _event(self, session: Session, job: Job, **kwargs: Any) -> None:
        append_event(session, trace_id=job.case_id, run_id=job.id, **kwargs)

    def _set_case(self, session: Session, case_id: str, status: str) -> None:
        case = session.get(Case, case_id)
        case.status = status
        case.updated_at = func.clock_timestamp()

    def _begin_step(self, job: Job, step: str, previous_role: str | None) -> float:
        role = STEP_ROLES[step]
        with session_scope(self.factory) as session:
            jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
            if previous_role:
                self._event(session, job, event_type="handoff", role_id=previous_role,
                            target_role_id=role, summary=f"Görev devredildi: {STEP_TITLES[step]}")
                self._event(session, job, event_type="task_assigned", role_id=role,
                            status="assigned", summary=f"Görev alındı: {STEP_TITLES[step]}")
            self._event(session, job, event_type="tool_started", role_id=role, status="running",
                        summary=STEP_TITLES[step], task_id=f"{job.id}:{step}")
            if step == "intake":
                self._set_case(session, job.case_id, "analyzing")
        return time.perf_counter()

    def _complete(self, job: Job, step: str, result: ToolResult, started: float,
                  extra: Callable[[Session], None] | None = None) -> None:
        role = STEP_ROLES[step]
        with session_scope(self.factory) as session:
            jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
            output = {**result.output, "summary": result.summary, "flags": result.flags}
            if result.ok:
                self._record(session, job, step, "completed", output, started)
                self._event(session, job, event_type="tool_completed", role_id=role,
                            status="completed", summary=result.summary,
                            task_id=f"{job.id}:{step}",
                            cost_delta={"wall_ms": int((time.perf_counter() - started) * 1000)})
                if extra:
                    extra(session)
                return
            self._record(session, job, step, "failed", {**output, "error_code": result.error_code},
                         started)
            self._event(session, job, event_type="tool_failed", role_id=role, status="failed",
                        summary=result.summary, error_code=result.error_code,
                        task_id=f"{job.id}:{step}")
            self._event(session, job, event_type="chain_stopped", role_id="supervisor",
                        status="failed", error_code=result.error_code,
                        summary=f"Zincir durduruldu: {result.summary}")
            self._set_case(session, job.case_id, "failed")
            jobs.finish(session, job.id, self.worker_id, "failed", result.error_code)
        raise _Stop("failed")

    # ---- adımlar ------------------------------------------------------------------------

    def _intake(self, job: Job, case: Case) -> ToolResult:
        route = [STEP_ROLES[s] for s in ("data", "vision", "validate")]
        return ToolResult(True, "Vaka kabul edildi. Rota: Veri Uzmanı → Görsel Analist → Denetçi.",
                          {"route": route, "not_called": NOT_CALLED, "policy": "rule_router_v1",
                           "llm_used": False})

    def _vision(self, job: Job, asset: Asset) -> dict[str, Any]:
        last_sent = {"done": -1}

        def progress(done: int, total: int) -> None:
            if done == last_sent["done"]:
                return
            last_sent["done"] = done
            with session_scope(self.factory) as session:
                jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
                self._event(session, job, event_type="tool_progress", role_id="vision_analyst",
                            status="running", task_id=f"{job.id}:vision",
                            summary=f"Normal referans bankası: {done}/{total} görüntü",
                            progress={"completed": done, "total": total, "unit": "görüntü"})

        return self.vision_tool(self.root / asset.raw_uri, asset.category, progress)

    # ---- ana akış -----------------------------------------------------------------------

    def run(self, job: Job, stop_after: str | None = None,
            should_stop: Callable[[], bool] | None = None) -> str:
        """İşi yürütür. Dönüş: ``completed`` | ``failed`` | ``paused`` | ``interrupted``.

        ``should_stop`` her adımdan sonra sorulur; doğruysa iş kuyruğa geri bırakılır (paused).
        ``stop_after`` yalnız testler içindir: worker'ın o adımdan sonra çöktüğünü taklit eder.
        """
        with session_scope(self.factory) as session:
            case = session.get(Case, job.case_id)
            asset = session.get(Asset, case.asset_id)
            done = {k: dict(v.output) for k, v in self._done_steps(session, job.id).items()}
        analysis: dict[str, Any] | None = done.get("vision")
        previous: str | None = None
        try:
            for step in STEPS:
                if step in done:
                    previous = STEP_ROLES[step]
                    continue
                started = self._begin_step(job, step, previous)
                if step == "intake":
                    self._complete(job, step, self._intake(job, case), started)
                elif step == "data":
                    self._complete(job, step, check_asset(self.root, asset), started)
                elif step == "vision":
                    try:
                        analysis = self._vision(job, asset)
                    except Exception as exc:  # model hatası zinciri düzgünce durdurur
                        self._complete(job, step, ToolResult(
                            False, f"Görsel analiz başarısız: {exc}", error_code="TOOL_ERROR"),
                            started)
                    ratio = analysis["score"] / max(analysis["normal_reference_max"], 1e-9)
                    summary = (f"Skor {analysis['score']:.2f} · normal referans aralığı ≤ "
                               f"{analysis['normal_reference_max']:.2f} (oran {ratio:.2f})")

                    def save_prediction(session: Session, data=analysis) -> None:
                        session.add(Prediction(
                            id=f"pred_{uuid.uuid4().hex[:12]}", case_id=job.case_id,
                            asset_id=asset.id, model_version=data["model_version"],
                            score=data["score"], normal_reference_max=data["normal_reference_max"],
                            heatmap_uri=data["heatmap_uri"], overlay_uri=data["overlay_uri"],
                            details={"bank": data.get("bank"),
                                     "reference_scores": data.get("reference_scores"),
                                     "grid_max_position": data.get("grid_max_position")},
                        ))

                    self._complete(job, step, ToolResult(True, summary, analysis), started,
                                   save_prediction)
                elif step == "validate":
                    self._complete(job, step, validate_result(self.root, analysis or {}), started)
                elif step == "finalize":
                    def to_review(session: Session) -> None:
                        self._set_case(session, job.case_id, "awaiting_review")
                        self._event(session, job, event_type="review_requested",
                                    role_id="human_review", status="waiting_human",
                                    summary="Vaka insan incelemesine hazır: kararı sen ver")
                        jobs.finish(session, job.id, self.worker_id, "completed")

                    self._complete(job, step, ToolResult(
                        True, "Sonuç toplandı; vaka İnsan Onay Masası'na gönderildi."),
                        started, to_review)
                previous = STEP_ROLES[step]
                if stop_after == step:
                    return "interrupted"
                if should_stop and should_stop() and step != STEPS[-1]:
                    with session_scope(self.factory) as session:
                        jobs.release(session, job.id, self.worker_id)
                    return "paused"
        except _Stop as stop:
            return stop.outcome
        return "completed"
