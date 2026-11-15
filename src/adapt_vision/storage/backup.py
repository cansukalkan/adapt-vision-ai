"""Yedek alma ve geri yükleme doğrulaması (needs §30.5, FR-31, AC-33).

Yedek üç parçadır (``backups/<zaman>/``, git dışı):
1. ``metadata.dump``: PostgreSQL ``pg_dump`` (özel biçim), veri tabanı container'ında alınır.
2. ``files_manifest.json``: üretilen dosyaların (ısı haritaları, normal bankalar) SHA-256 listesi.
   Görüntü/model dosyaları dump'ın parçası değildir; manifest onların hâlâ aynı olduğunu kanıtlar.
3. ``summary.json``: tablo satır sayıları, son olay numarası, şema sürümü.

Tutarlı bir anlık görüntü için çalışan iş varken yedek alınmaz.

**Doğrulama:** yedek geçici, boş bir veri tabanına geri yüklenir. Tablo sayıları, ilişkiler,
son olay imleci, şema sürümü ve dosya özetleri karşılaştırılır; örnek bir vaka açılır; geçici
veri tabanı silinir. "Yedek dosyası oluştu" tek başına başarı sayılmaz.

Named volume kalıcılığı yedek değildir.
"""

from __future__ import annotations

import json
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text

from adapt_vision.data.manifest import build_manifest, verify_manifest
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.files import write_json_atomic
from adapt_vision.storage.models import Base

ORPHAN_CHECKS = {
    "vaka → görüntü": "SELECT count(*) FROM cases c LEFT JOIN assets a ON a.id = c.asset_id "
                      "WHERE a.id IS NULL",
    "tahmin → vaka": "SELECT count(*) FROM predictions p LEFT JOIN cases c ON c.id = p.case_id "
                     "WHERE c.id IS NULL",
    "adım sonucu → iş": "SELECT count(*) FROM agent_results r LEFT JOIN jobs j ON j.id = r.job_id "
                        "WHERE j.id IS NULL",
    "aday → kampanya": "SELECT count(*) FROM campaign_candidates x LEFT JOIN campaigns c "
                       "ON c.id = x.campaign_id WHERE c.id IS NULL",
}
FILE_ROOTS = ("artifacts", "cache/banks")


def _docker(project_root: Path, args: list[str], stdin: bytes | None = None) -> bytes:
    result = subprocess.run(["docker", "compose", "exec", "-T", "db", *args], cwd=project_root,
                            input=stdin, capture_output=True, check=False)
    if result.returncode != 0:
        detail = result.stderr.decode(errors="replace")[:300]
        raise AppError(ErrorCode.TOOL_ERROR, f"Veri tabanı komutu başarısız: {detail}", 500)
    return result.stdout


def _counts(url: str) -> dict[str, Any]:
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            tables = {t.name: connection.execute(text(f"SELECT count(*) FROM {t.name}")).scalar()
                      for t in Base.metadata.sorted_tables}
            return {
                "tables": tables,
                "last_event_seq": connection.execute(text(
                    "SELECT coalesce(max(seq), 0) FROM events")).scalar(),
                "schema_revision": connection.execute(text(
                    "SELECT version_num FROM alembic_version")).scalar(),
                "orphans": {name: connection.execute(text(sql)).scalar()
                            for name, sql in ORPHAN_CHECKS.items()},
                "running_jobs": connection.execute(text(
                    "SELECT count(*) FROM jobs WHERE status = 'running'")).scalar(),
            }
    finally:
        engine.dispose()


def _files_manifest(project_root: Path) -> dict[str, Any]:
    combined: dict[str, Any] = {"roots": {}}
    for root in FILE_ROOTS:
        path = project_root / root
        combined["roots"][root] = build_manifest(path, root, None) if path.is_dir() else None
    return combined


def create_backup(project_root: Path, database_url: str, db_name: str, db_user: str,
                  out_root: Path) -> Path:
    state = _counts(database_url)
    if state["running_jobs"]:
        raise AppError(ErrorCode.TOOL_ERROR, "Çalışan iş var; tutarlı yedek için önce ajan "
                       "sürecini durdurun veya oturumu duraklatın.", 409)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = out_root / stamp
    target.mkdir(parents=True, exist_ok=False)
    dump = _docker(project_root, ["pg_dump", "-U", db_user, "-d", db_name, "-Fc"])
    (target / "metadata.dump").write_bytes(dump)
    write_json_atomic(_files_manifest(project_root), target / "files_manifest.json")
    write_json_atomic({"created_at": stamp, "database": db_name, "dump_bytes": len(dump),
                       **{k: v for k, v in state.items() if k != "running_jobs"}},
                      target / "summary.json")
    return target


def verify_backup(project_root: Path, backup_dir: Path, base_url: str, db_user: str,
                  sample_case_id: str | None = None) -> dict[str, Any]:
    summary = json.loads((backup_dir / "summary.json").read_text(encoding="utf-8"))
    temp = f"adapt_restore_{uuid.uuid4().hex[:8]}"
    _docker(project_root, ["createdb", "-U", db_user, temp])
    report: dict[str, Any] = {"backup": backup_dir.name, "temp_database": temp, "checks": {}}
    try:
        _docker(project_root, ["pg_restore", "-U", db_user, "-d", temp, "--no-owner"],
                stdin=(backup_dir / "metadata.dump").read_bytes())
        restored_url = base_url.rsplit("/", 1)[0] + f"/{temp}"
        restored = _counts(restored_url)
        checks = report["checks"]
        checks["tablo_sayilari"] = restored["tables"] == summary["tables"]
        checks["son_olay_imleci"] = restored["last_event_seq"] == summary["last_event_seq"]
        checks["sema_surumu"] = restored["schema_revision"] == summary["schema_revision"]
        checks["yetim_kayit_yok"] = all(v == 0 for v in restored["orphans"].values())
        files = json.loads((backup_dir / "files_manifest.json").read_text(encoding="utf-8"))
        file_ok = True
        for root, manifest in files["roots"].items():
            if manifest is not None:
                file_ok &= verify_manifest(project_root / root, manifest).ok
        checks["dosya_ozetleri"] = file_ok
        if sample_case_id:
            engine = create_engine(restored_url)
            with engine.connect() as connection:
                row = connection.execute(text(
                    "SELECT c.title, a.raw_uri FROM cases c JOIN assets a ON a.id = c.asset_id "
                    "WHERE c.id = :i"), {"i": sample_case_id}).first()
            engine.dispose()
            checks["ornek_vaka_acildi"] = row is not None
            report["sample_case"] = {"id": sample_case_id, "title": row[0] if row else None}
        report["restored"] = restored
        report["ok"] = all(checks.values())
    finally:
        _docker(project_root, ["dropdb", "-U", db_user, temp])
    write_json_atomic(report, backup_dir / "restore_check.json")
    return report
