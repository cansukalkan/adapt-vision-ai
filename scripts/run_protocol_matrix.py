"""Ön kayıtlı bir matrisi baştan sona yürütür (DEC-015 uygulama notları).

Çalışma oturumu kuralı (60 dakika, 55. dakikadan sonra yeni iş yok) korunur: bu betik
oturum açar, ajan sürecini (worker) başlatır; oturum yeni iş alamaz hâle gelince çalışan iş
bitene kadar bekler, oturumu kapatır ve yenisini açar. Bütün kampanyalar tamamlanınca durur.

Kullanım (ayrı veri tabanı ve protokol ortam değişkenleriyle):

    ADAPT_DATABASE_URL=.../adapt_exp ADAPT_PROTOCOL=protocol_v2 \
        uv run python scripts/run_protocol_matrix.py

Kampanyalar önceden ``adapt experiment matrix --protocol protocol_v2`` ile sıraya alınmış
olmalıdır. Betik seçim ya da sonuç üzerinde hiçbir karar vermez.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime

from sqlalchemy import func, select

from adapt_vision.config import get_settings
from adapt_vision.experiments.protocol import load_protocol, protocol_path
from adapt_vision.storage.db import make_engine, make_session_factory, session_scope
from adapt_vision.storage.models import Campaign, Job
from adapt_vision.storage.sessions_repo import close_session, get_status, start_session

POLL = 20.0
WORKER_CMD = [shutil.which("adapt", path=os.path.dirname(sys.executable)) or "adapt", "worker"]


def log(message: str) -> None:
    print(f"{datetime.now(UTC):%H:%M:%S} {message}", flush=True)


def counts(factory, protocol_id: str) -> dict[str, int]:
    with session_scope(factory) as session:
        rows = session.execute(select(Campaign.status, func.count()).where(
            Campaign.protocol_id == protocol_id).group_by(Campaign.status)).all()
    return {status: n for status, n in rows}


def running_jobs(factory) -> int:
    with session_scope(factory) as session:
        return session.scalar(select(func.count()).select_from(Job)
                              .where(Job.status == "running")) or 0


def main() -> int:
    protocol_id = os.environ.get("ADAPT_PROTOCOL") or "protocol_v1"
    protocol = load_protocol(protocol_path(protocol_id))
    settings = get_settings()
    engine = make_engine(settings.database_url)
    factory = make_session_factory(engine)
    total = sum(counts(factory, protocol_id).values())
    if not total:
        log("Sırada kampanya yok; önce 'adapt experiment matrix --protocol ...'.")
        return 1
    log(f"{protocol['protocol_id']}: {total} kampanya · veri tabanı "
        f"{settings.database_url.rsplit('/', 1)[-1]}")
    worker = subprocess.Popen(WORKER_CMD,
                              env=os.environ.copy())
    last = None
    try:
        while True:
            state = counts(factory, protocol_id)
            done = state.get("completed", 0)
            if state != last:
                log(f"durum {state}")
                last = state
            if done == total:
                log("Matris tamamlandı.")
                return 0
            if any(s not in ("completed", "queued", "running", "paused") for s in state):
                log(f"Beklenmeyen kampanya durumu: {state}")
            if worker.poll() is not None:
                log(f"Ajan süreci kapandı (kod {worker.returncode}); yeniden başlatılıyor.")
                worker = subprocess.Popen(
                    WORKER_CMD,
                    env=os.environ.copy())
            with session_scope(factory) as session:
                status = get_status(session)
            if status is None:
                with session_scope(factory) as session:
                    opened = start_session(session, f"{protocol_id} matrisi")
                log(f"Oturum açıldı: {opened.session_id}")
            elif not status.can_start_new_work and running_jobs(factory) == 0:
                with session_scope(factory) as session:
                    close_session(session, status.session_id)
                log(f"Oturum kapatıldı: {status.session_id} "
                    f"({status.elapsed_seconds / 60:.0f} dk)")
            time.sleep(POLL)
    finally:
        worker.terminate()
        try:
            worker.wait(timeout=60)
        except subprocess.TimeoutExpired:
            worker.kill()
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
