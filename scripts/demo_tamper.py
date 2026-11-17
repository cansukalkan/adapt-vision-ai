"""Demo: Hakem sonradan yapılan değişikliği yakalar mı? (veri tabanına KALICI değişiklik yapmaz)

Kullanım:  uv run python scripts/demo_tamper.py <case_id>

1. Vakanın Hakem denetimi olduğu gibi çalıştırılır (beklenen: 9/9).
2. Aynı veri tabanı işleminde, "Patch Eşleştirici"nin saklanan mesajı değiştirilir. Örnek: biri
   kayıtta önerilen eylemi "vakayı engelle" yapmış olsun.
3. Hakem yeniden çalıştırılır: imza denetimi düşer ve değişen mesaj adıyla gösterilir.
4. İşlem GERİ ALINIR (rollback). Veri tabanında hiçbir şey değişmez.
"""

from __future__ import annotations

import sys

from sqlalchemy import select

from adapt_vision.agents.judge import judge_case
from adapt_vision.agents.pipeline import CasePipeline
from adapt_vision.config import get_settings
from adapt_vision.domain.security import KeyStore
from adapt_vision.storage.db import make_engine, make_session_factory
from adapt_vision.storage.models import AgentMessageRow, AgentResult


def show(title: str, report: dict) -> None:
    ok = sum(c["ok"] for c in report["checks"])
    print(f"\n{title}: {'GEÇTİ' if report['passed'] else 'GEÇMEDİ'} ({ok}/{len(report['checks'])})")
    for check in report["checks"]:
        mark = "✓" if check["ok"] else ("✕" if check["critical"] else "!")
        print(f"  {mark} {check['title']} — {check['detail']}")


def main(case_id: str) -> None:
    settings = get_settings()
    engine = make_engine(settings.database_url)
    session = make_session_factory(engine)()
    keystore = KeyStore()
    try:
        results = list(session.scalars(select(AgentResult).where(AgentResult.case_id == case_id)
                                       .order_by(AgentResult.created_at)))
        if not results:
            raise SystemExit(f"Vaka bulunamadı ya da analiz edilmemiş: {case_id}")
        job_id = results[-1].job_id
        done = {r.step: dict(r.output) for r in results if r.job_id == job_id}
        planned = [s for s, _ in CasePipeline._plan(CasePipeline, done)
                   if s not in ("judge", "finalize")]
        show("1) Olduğu gibi", judge_case(session, job_id, case_id, planned, done, keystore,
                                          settings.project_root))

        row = session.scalars(select(AgentMessageRow).where(
            AgentMessageRow.job_id == job_id, AgentMessageRow.step == "match")).one()
        print(f"\n2) Saklanan mesaj değiştiriliyor: adım '{row.step}', rol '{row.role}', önerilen "
              f"eylem '{row.body.get('proposed_action')}' → 'block_case' (imza aynı kalıyor)")
        row.body = {**row.body, "proposed_action": "block_case"}
        session.flush()
        show("3) Değişiklikten sonra", judge_case(session, job_id, case_id, planned, done,
                                                  keystore, settings.project_root))
    finally:
        session.rollback()
        session.close()
        engine.dispose()
        print("\n4) İşlem geri alındı: veri tabanında hiçbir şey değişmedi.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Kullanım: uv run python scripts/demo_tamper.py <case_id>")
    main(sys.argv[1])
