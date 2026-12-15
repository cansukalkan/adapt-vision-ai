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
import time
from collections.abc import Callable

import psycopg
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import OperationalError

from adapt_vision.agents.bank_update_runner import BankUpdateRunner
from adapt_vision.agents.campaign_pipeline import CampaignPipeline
from adapt_vision.agents.case_tools import RealCaseTools
from adapt_vision.agents.consistency_runner import ConsistencyRunner
from adapt_vision.agents.pipeline import ROLE_OF, CasePipeline
from adapt_vision.config import Settings
from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.data.split_lock import load_locked_split
from adapt_vision.experiments.cost import CostModel
from adapt_vision.experiments.dbade import DbadeParams, Priors
from adapt_vision.experiments.evaluate import CandidateEvaluator, ModelConfig
from adapt_vision.experiments.policies import load_catalog, quality_signal
from adapt_vision.experiments.protocol import catalog_file, load_protocol, protocol_path
from adapt_vision.experiments.selector import SelectionContext
from adapt_vision.storage import jobs
from adapt_vision.storage.campaigns_repo import CAMPAIGN_JOB
from adapt_vision.storage.db import make_engine, make_session_factory, session_scope
from adapt_vision.storage.health_repo import latest_health
from adapt_vision.storage.models import Worker as WorkerRow
from adapt_vision.storage.sessions_repo import get_status
from adapt_vision.vision.analyzer import AnalyzerPaths

POLL_SECONDS = 3.0
MAX_RECONNECT_DELAY = 30.0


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
        gallery_file=root / "demo" / "gallery" / "gallery.json",
    )


def make_case_tools(settings: Settings) -> RealCaseTools:
    """Vaka zincirinin alt rolleri için gerçek araçlar (banka, özellik, eşleştirme…)."""
    return RealCaseTools(analyzer_paths(settings))


def campaign_protocol_path():
    """Ajan sürecinin kullandığı protokol: ``ADAPT_PROTOCOL`` (ör. ``protocol_v2``) ya da v1."""
    return protocol_path(os.environ.get("ADAPT_PROTOCOL") or None)


def make_campaign_tools(settings: Settings, factory, protocol_file=None):
    """Kampanya için gerçek değerlendirici ve kalite sinyali (kategori başına bir kez kurulur).

    Katalog ve D-BADE parametreleri protokolden gelir; v2 kataloğu v1'in üst kümesidir
    (aynı eylemler, aynı başlangıç; yalnız ek koşullar)."""
    import json

    protocol_file = protocol_file or campaign_protocol_path()
    protocol = load_protocol(protocol_file) if protocol_file.is_file() else {}
    catalog = load_catalog(settings.project_root / catalog_file(protocol), protocol_file) \
        if protocol else load_catalog()
    paths = analyzer_paths(settings)
    guard = SplitGuard(load_locked_split(paths.split_file), paths.raw_root)
    fixtures = json.loads(paths.fixtures_file.read_text(encoding="utf-8"))
    excluded = {paths.raw_root / f["source_path"] for f in fixtures["fixtures"]}
    evaluators: dict[tuple[str, int], CandidateEvaluator] = {}
    root = settings.project_root
    calibration = root / protocol.get("cost_calibration_file", "yok")
    cost_model = CostModel.load(calibration) if calibration.is_file() else None
    priors_file = root / protocol.get("priors_file", "yok")
    priors = Priors.load(priors_file) if priors_file.is_file() else None
    params = DbadeParams.from_protocol(protocol["dbade"]) if protocol.get("dbade") else None

    def evaluator_for(category: str, seed: int) -> CandidateEvaluator:
        """Seed banka örneklemesini belirler; 0 eski varsayılan örneklemdir (S3 pilotu)."""
        if (category, seed) not in evaluators:
            evaluators[(category, seed)] = CandidateEvaluator(
                guard, category, catalog.conditions, paths.cache_dir, excluded,
                seed=seed or None, cost_model=cost_model,
                baseline=ModelConfig.from_dict(catalog.baseline))
        return evaluators[(category, seed)]

    def quality_for(category: str, spec, seed: int = 0):
        with session_scope(factory) as session:
            run, _ = latest_health(session, category)
            reference = run.summary["reference"]
        return quality_signal(guard, category, spec, reference, seed=seed)

    def context_for(signal) -> SelectionContext:
        return SelectionContext(signal=signal, priors=priors, params=params)

    return catalog, evaluator_for, quality_for, context_for


class Worker:
    def __init__(self, settings: Settings, worker_id: str | None = None,
                 log: Callable[[str], None] = print):
        self.settings = settings
        self.worker_id = worker_id or default_worker_id()
        self.log = log
        self.engine = make_engine(settings.database_url)
        self.factory = make_session_factory(self.engine)
        self._campaigns: CampaignPipeline | None = None
        tools = make_case_tools(settings)
        self.pipeline = CasePipeline(self.factory, settings.project_root, tools,
                                     self.worker_id, auto_route=settings.auto_route,
                                     audit_rate=settings.audit_rate)
        # "Ek kanıt iste" işi aynı araçları (aynı model ve önbellek) kullanır.
        self.evidence = ConsistencyRunner(self.factory, settings.project_root, tools,
                                          self.worker_id, ROLE_OF["heatmap"])
        # DEC-018 §2: onaylı adayı bankaya ekleyen iş (Banka Sorumlusu)
        self.bank_update = BankUpdateRunner(self.factory, settings.project_root, tools,
                                            self.worker_id, ROLE_OF["bank"])
        self.stopping = False
        self.reconnects = 0
        self._sleep = time.sleep

    def _beat(self, status: str, job_id: str | None = None) -> None:
        values = {"id": self.worker_id, "status": status, "pid": os.getpid(),
                  "current_job_id": job_id, "last_seen_at": func.clock_timestamp()}
        statement = insert(WorkerRow).values(**values).on_conflict_do_update(
            index_elements=["id"], set_={k: v for k, v in values.items() if k != "id"})
        with session_scope(self.factory) as session:
            session.execute(statement)

    @property
    def campaigns(self) -> CampaignPipeline:
        if self._campaigns is None:
            catalog, evaluator_for, quality_for, context_for = make_campaign_tools(
                self.settings, self.factory)
            self._campaigns = CampaignPipeline(self.factory, catalog, evaluator_for, quality_for,
                                               self.worker_id, context_for)
        return self._campaigns

    def _claimable(self, session) -> tuple[tuple[str, ...], str | None]:
        """Açık ve iş başlatabilen oturum yoksa deney kampanyası sahiplenilmez.
        Dönüş: (alınabilecek iş türleri, açık oturum kimliği)."""
        status = get_status(session)
        if status is not None and status.can_start_new_work:
            return (jobs.CASE_PIPELINE, jobs.CASE_EVIDENCE, jobs.BANK_UPDATE,
                    CAMPAIGN_JOB), status.session_id
        return ((jobs.CASE_PIPELINE, jobs.CASE_EVIDENCE, jobs.BANK_UPDATE),
                status.session_id if status else None)

    def _request_stop(self, *_args) -> None:
        if not self.stopping:
            self.log("Durduruluyor: çalışan adım bitince iş kuyruğa geri bırakılacak…")
        self.stopping = True

    def run(self, once: bool = False) -> None:
        """Ana döngü. Veri tabanı bağlantısı koparsa süreç kapanmaz (PB-51): artan aralıklarla
        (1, 2, 4 … en fazla 30 sn) yeniden bağlanmayı dener. Bağlanınca yarım kalan kendi işini
        kuyruğa geri alır; tamamlanmış adımlar tekrar yapılmaz."""
        signal.signal(signal.SIGINT, self._request_stop)
        signal.signal(signal.SIGTERM, self._request_stop)  # docker stop
        delay = 1.0
        while not self.stopping:
            try:
                self._serve(once)
                break
            except (psycopg.OperationalError, OperationalError) as exc:
                if once:
                    raise
                self.reconnects += 1
                self.log(f"Veri tabanı bağlantısı koptu ({type(exc).__name__}); {delay:.0f} sn "
                         "sonra yeniden denenecek…")
                self.engine.dispose()  # bozuk bağlantılar havuzdan atılsın
                waited = 0.0
                while waited < delay and not self.stopping:
                    self._sleep(0.5)
                    waited += 0.5
                delay = min(delay * 2, MAX_RECONNECT_DELAY)
        try:
            self._beat("stopped")
        except (psycopg.OperationalError, OperationalError):
            self.log("Kapanış kaydı yazılamadı: veri tabanına ulaşılamıyor.")
        self.engine.dispose()
        self.log("Ajan süreci kapandı.")

    def _serve(self, once: bool) -> None:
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
                    kinds, current_session = self._claimable(session)
                    job = jobs.claim_next(session, self.worker_id, 120, kinds, current_session)
                if job is not None:
                    self._beat("busy", job.id)
                    self.log(f"İş alındı: {job.id} (vaka {job.case_id})")
                    runner = (self.campaigns if job.kind == CAMPAIGN_JOB else self.evidence
                              if job.kind == jobs.CASE_EVIDENCE else self.bank_update
                              if job.kind == jobs.BANK_UPDATE else self.pipeline)
                    outcome = runner.run(job, should_stop=lambda: self.stopping)
                    self.log(f"İş bitti: {job.id} → {outcome}")
                    if once:
                        break
                    continue
                if once:
                    break
                # Yeni iş bildirimi gelene kadar (en fazla POLL_SECONDS) bekle.
                for _ in listener.notifies(timeout=POLL_SECONDS, stop_after=1):
                    pass
