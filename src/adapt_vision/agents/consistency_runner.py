""""Ek kanıt iste" işi: dönüşüm altında tutarlılık kanıtı (Öncelik 6 / A).

İnsan Onay Masası'nda "Ek kanıt iste" seçilince vaka için ``case_evidence`` işi kuyruğa alınır.
Worker bu işi alır, vakanın görüntüsünün ürüne uygun kopyalarını skorlar (``vision/tta.py``),
her kopyanın ısı haritası bindirmesini kaydeder ve sonucu ``agent_results``'a
``consistency`` adımı olarak yazar. Vaka durumu değişmez ("Ek kanıt istendi"); son karar yine
insanındır.

Bu kanıt **gerçek başka açı değildir**: MVTec AD'de her örnek tek fotoğraftır.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from adapt_vision.domain.errors import AppError
from adapt_vision.storage import jobs
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.events import append_event
from adapt_vision.storage.models import AgentResult, Asset, Case, Job

STEP = "consistency"
LEASE_SECONDS = 120


class ConsistencyRunner:
    def __init__(self, session_factory: sessionmaker[Session], project_root: Path, tools,
                 worker_id: str, role_id: str):
        self.factory = session_factory
        self.root = project_root
        self.tools = tools
        self.worker_id = worker_id
        self.role_id = role_id

    def run(self, job: Job, should_stop: Callable[[], bool] | None = None) -> str:
        del should_stop  # tek adımlık iş; yarıda bırakılacak ara nokta yok
        with session_scope(self.factory) as session:
            case = session.get(Case, job.case_id)
            asset = session.get(Asset, case.asset_id)
            path, category = self.root / asset.raw_uri, asset.category
            append_event(session, trace_id=job.case_id, run_id=job.id, role_id=self.role_id,
                         event_type="tool_started", status="running", task_id=f"{job.id}:{STEP}",
                         summary="Ek kanıt: görüntünün dönüştürülmüş kopyaları skorlanıyor")
        started = time.perf_counter()
        try:
            output = self.tools.consistency_evidence(path, category)
            status, error_code = "completed", None
            summary = output["verdict_text"]
        except (AppError, OSError, ValueError) as exc:
            output, status = {}, "failed"
            error_code = getattr(getattr(exc, "code", None), "value", None) or type(exc).__name__
            summary = f"Ek kanıt üretilemedi: {exc}"
        elapsed = int((time.perf_counter() - started) * 1000)
        with session_scope(self.factory) as session:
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
