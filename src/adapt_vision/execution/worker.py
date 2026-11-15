"""Ajan süreci (worker): kuyruktan iş alır ve vaka zincirini yürütür.

- Aynı anda tek iş çalışır (needs §9.2).
- Açılışta, önceki çalışmadan yarım kalan kendi işlerini kuyruğa geri alır.
- Yeni iş gelince PostgreSQL bildirimiyle (``LISTEN adapt_jobs``) hemen uyanır; bildirim
  kaçarsa birkaç saniyede bir kuyruğa yine bakar.
- ``Ctrl+C``: yeni iş alınmaz; çalışan adım biter, iş kuyruğa geri bırakılır.
- Her döngüde ``workers`` tablosuna kalp atışı yazılır; arayüz süreç kapalıysa bunu gösterir.
"""

from __future__ import annotations

import os
import signal
import socket
from collections.abc import Callable

import psycopg
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert

from adapt_vision.agents.pipeline import CasePipeline
from adapt_vision.config import Settings
from adapt_vision.storage import jobs
from adapt_vision.storage.db import make_engine, make_session_factory, session_scope
from adapt_vision.storage.models import Worker as WorkerRow
from adapt_vision.vision.analyzer import Analyzer, AnalyzerPaths

POLL_SECONDS = 3.0


def default_worker_id() -> str:
    return f"{socket.gethostname()}:worker"


def analyzer_paths(settings: Settings) -> AnalyzerPaths:
    root = settings.project_root
    return AnalyzerPaths(
        project_root=root,
        raw_root=settings.raw_root / "mvtec_ad",
        split_file=settings.locked_split_file,  # kilitli split zorunlu (DEC-003)
        fixtures_file=root / "demo" / "fixtures" / "fixtures.json",
        cache_dir=root / "cache",
        artifacts_dir=root / "artifacts",
    )


def make_vision_tool(settings: Settings):
    analyzer = Analyzer(analyzer_paths(settings))

    def tool(image_path, category, progress):
        return analyzer.analyze(image_path, category, progress)

    return tool


class Worker:
    def __init__(self, settings: Settings, worker_id: str | None = None,
                 log: Callable[[str], None] = print):
        self.settings = settings
        self.worker_id = worker_id or default_worker_id()
        self.log = log
        self.engine = make_engine(settings.database_url)
        self.factory = make_session_factory(self.engine)
        self.pipeline = CasePipeline(self.factory, settings.project_root,
                                     make_vision_tool(settings), self.worker_id)
        self.stopping = False

    def _beat(self, status: str, job_id: str | None = None) -> None:
        values = {"id": self.worker_id, "status": status, "pid": os.getpid(),
                  "current_job_id": job_id, "last_seen_at": func.clock_timestamp()}
        statement = insert(WorkerRow).values(**values).on_conflict_do_update(
            index_elements=["id"], set_={k: v for k, v in values.items() if k != "id"})
        with session_scope(self.factory) as session:
            session.execute(statement)

    def _request_stop(self, *_args) -> None:
        if not self.stopping:
            self.log("Durduruluyor: çalışan adım bitince iş kuyruğa geri bırakılacak…")
        self.stopping = True

    def run(self, once: bool = False) -> None:
        signal.signal(signal.SIGINT, self._request_stop)
        signal.signal(signal.SIGTERM, self._request_stop)  # docker stop
        with session_scope(self.factory) as session:
            requeued = jobs.reconcile_orphaned(session, self.worker_id)
        if requeued:
            self.log(f"Yarım kalan {len(requeued)} iş kuyruğa geri alındı.")
        listen_url = self.settings.database_url.replace("postgresql+psycopg://", "postgresql://")
        with psycopg.connect(listen_url, autocommit=True) as listener:
            listener.execute("LISTEN adapt_jobs")
            self.log(f"Ajan süreci hazır ({self.worker_id}). Yeni vakalar bekleniyor…")
            while not self.stopping:
                self._beat("idle")
                with session_scope(self.factory) as session:
                    jobs.reconcile_expired(session)
                    job = jobs.claim_next(session, self.worker_id, 120)
                if job is not None:
                    self._beat("busy", job.id)
                    self.log(f"İş alındı: {job.id} (vaka {job.case_id})")
                    outcome = self.pipeline.run(job, should_stop=lambda: self.stopping)
                    self.log(f"İş bitti: {job.id} → {outcome}")
                    if once:
                        break
                    continue
                if once:
                    break
                # Yeni iş bildirimi gelene kadar (en fazla POLL_SECONDS) bekle.
                for _ in listener.notifies(timeout=POLL_SECONDS, stop_after=1):
                    pass
        self._beat("stopped")
        self.engine.dispose()
        self.log("Ajan süreci kapandı.")
