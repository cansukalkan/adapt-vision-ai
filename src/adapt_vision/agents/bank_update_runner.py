"""Geri besleme döngüsü: insan onaylı sağlam görüntüyü bellek bankasına ekleme işi (DEC-018 §2).

Akış: insan modelin "kusurlu" dediği vakayı "Reddet: bu aslında sağlam" ile kapatır → görüntü aday
kuyruğuna girer → insan adayı ayrıca onaylar → bu iş (``bank_update``) çalışır:

1. SplitGuard: görüntü final test olamaz (olursa iş reddedilir).
2. Görüntü o ürünün bellek bankasına eklenir (yalnız bankaya; referans görüntüleri değişmez).
3. Eşik ``dev_search``'te Youden ile yeniden seçilir (bankaya eklenenler hariç).
4. Yeni kayıt sürümü açılır (ör. ``v3.2-gb1``); eski sürüm silinmez.
5. Güvenlik kapısı: ``dev_confirm`` dengeli doğruluğu düşmüyorsa yeni sürüm etkin olur.

Ağır iş araçtadır (``tools.apply_feedback``); bu sınıf yalnız kuyruğu, kaydı ve olayları yönetir.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from pathlib import Path

from sqlalchemy import func
from sqlalchemy.orm import Session, sessionmaker

from adapt_vision.domain.errors import AppError
from adapt_vision.storage import jobs
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.events import append_event
from adapt_vision.storage.models import AgentResult, Asset, BankCandidate, Case, Job

STEP = "bank_update"


class BankUpdateRunner:
    def __init__(self, session_factory: sessionmaker[Session], project_root: Path, tools,
                 worker_id: str, role_id: str):
        self.factory = session_factory
        self.root = project_root
        self.tools = tools
        self.worker_id = worker_id
        self.role_id = role_id

    def run(self, job: Job, should_stop: Callable[[], bool] | None = None) -> str:
        del should_stop  # tek adımlık iş
        with session_scope(self.factory) as session:
            candidate = session.get(BankCandidate, job.payload["candidate_id"])
            case = session.get(Case, candidate.case_id)
            asset = session.get(Asset, case.asset_id)
            category, image = candidate.category, asset.raw_uri
            append_event(session, trace_id=case.id, run_id=job.id, role_id=self.role_id,
                         event_type="tool_started", status="running", task_id=f"{job.id}:{STEP}",
                         summary="Geri besleme: onaylı sağlam görüntü bankaya ekleniyor, "
                                 "eşik yeniden kalibre ediliyor")
        started = time.perf_counter()
        try:
            output = self.tools.apply_feedback(category, image)
            status, error_code = "completed", None
            summary = output["summary"]
        except (AppError, OSError, ValueError) as exc:
            output, status = {}, "failed"
            error_code = getattr(getattr(exc, "code", None), "value", None) or type(exc).__name__
            summary = f"Banka güncellenemedi: {getattr(exc, 'message', exc)}"
        elapsed = int((time.perf_counter() - started) * 1000)
        with session_scope(self.factory) as session:
            candidate = session.get(BankCandidate, job.payload["candidate_id"])
            candidate.status = "applied" if status == "completed" else "failed"
            candidate.result = {**output, "summary": summary}
            candidate.decided_at = candidate.decided_at or func.clock_timestamp()
            session.add(AgentResult(id=f"res_{uuid.uuid4().hex[:12]}", job_id=job.id,
                                    case_id=job.case_id, step=STEP, role_id=self.role_id,
                                    status=status, duration_ms=elapsed,
                                    output={**output, "summary": summary, "flags": []}))
            append_event(session, trace_id=job.case_id, run_id=job.id, role_id=self.role_id,
                         event_type="tool_completed" if status == "completed" else "tool_failed",
                         status=status, summary=summary, task_id=f"{job.id}:{STEP}",
                         error_code=error_code, cost_delta={"wall_ms": elapsed})
            jobs.finish(session, job.id, self.worker_id, status, error_code)
        return status
