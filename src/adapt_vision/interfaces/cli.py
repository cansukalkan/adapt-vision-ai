"""``adapt`` komut satırı aracı.

Örnekler::

    uv run adapt data verify      # veri klasörü manifestle aynı mı?
    uv run adapt db upgrade       # veri tabanı şemasını güncelle
    uv run adapt db seed          # demo görüntülerini veri tabanına kaydet
    uv run adapt serve            # API + 3D ofis: http://127.0.0.1:8000
"""

from __future__ import annotations

import json

import typer

from adapt_vision.config import get_settings
from adapt_vision.data import commands as data_commands

app = typer.Typer(help="ADAPT-Vision AI komutları", no_args_is_help=True)
data_app = typer.Typer(help="Veri seti işlemleri", no_args_is_help=True)
db_app = typer.Typer(help="Veri tabanı işlemleri", no_args_is_help=True)
app.add_typer(data_app, name="data")
app.add_typer(db_app, name="db")


@db_app.command("upgrade")
def db_upgrade() -> None:
    """Veri tabanı şemasını en son sürüme getirir (veri silmez)."""
    from adapt_vision.storage.db import current_revision, make_engine, upgrade_database

    settings = get_settings()
    upgrade_database(settings.database_url)
    engine = make_engine(settings.database_url)
    typer.echo(f"Şema sürümü: {current_revision(engine)}")
    engine.dispose()


@db_app.command("seed")
def db_seed() -> None:
    """Demo görüntülerini veri tabanına kaydeder. Tekrar çalıştırmak kayıt çoğaltmaz."""
    from adapt_vision.storage.db import make_engine, make_session_factory, session_scope
    from adapt_vision.storage.repositories import seed_fixtures

    settings = get_settings()
    paths = data_commands.Paths(settings)
    index = json.loads(paths.fixtures_index.read_text(encoding="utf-8"))
    engine = make_engine(settings.database_url)
    with session_scope(make_session_factory(engine)) as session:
        report = seed_fixtures(session, index, data_commands.MVTEC_SOURCE)
    engine.dispose()
    typer.echo(f"Eklenen: {report.inserted}, zaten vardı: {report.skipped}")


eval_app = typer.Typer(help="Geliştirme ölçümleri (yalnız dev_search)", no_args_is_help=True)
app.add_typer(eval_app, name="eval")


@eval_app.command("dev")
def eval_dev(
    category: str = typer.Option("capsule", help="Kategori"),
    model: str = typer.Option("mobilenet", help="mobilenet | classic"),
) -> None:
    """Bir modeli bir kategorinin dev_search bölmesinde ölçer; raporu reports/dev/ altına yazar."""
    from adapt_vision.evaluation.dev_eval import evaluate_partition
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.files import write_json_atomic
    from adapt_vision.vision.analyzer import Analyzer
    from adapt_vision.vision.classic import ClassicEncoder

    if model not in ("mobilenet", "classic"):
        typer.echo("Model 'mobilenet' ya da 'classic' olmalı.")
        raise typer.Exit(code=1)
    settings = get_settings()
    encoder = ClassicEncoder() if model == "classic" else None
    report = evaluate_partition(Analyzer(analyzer_paths(settings), encoder=encoder), category,
                                model)
    out = settings.project_root / "reports" / "dev" / f"{category}_{model}_dev_search.json"
    write_json_atomic(report, out)
    image, pixel = report["image"], report["pixel"]
    ci = image["auroc_ci95"]
    typer.echo(f"{category} · {model}: AUROC={image['auroc']:.3f} "
               f"[%95 GA {ci['low']:.3f}–{ci['high']:.3f}] AUPRC={image['auprc']:.3f} "
               f"pixel-AUROC={pixel['pixel_auroc']:.3f} (n={image['n']}, "
               f"kusurlu={image['n_anomalous']}) → {out}")


@app.command("worker")
def worker(once: bool = typer.Option(False, help="Tek iş yapıp çık (test için)")) -> None:
    """Ajan sürecini başlatır: vakaları kuyruktan alır ve ajan zincirini çalıştırır."""
    from adapt_vision.execution.worker import Worker

    Worker(get_settings(), log=typer.echo).run(once=once)


@app.command("serve")
def serve() -> None:
    """API'yi ve 3D ofisi başlatır (yalnız bu bilgisayardan erişilir)."""
    import uvicorn

    settings = get_settings()
    typer.echo(f"Ofis adresi: http://{settings.api_host}:{settings.api_port}  (durdurmak: Ctrl+C)")
    uvicorn.run("adapt_vision.interfaces.api:create_app", factory=True, host=settings.api_host,
                port=settings.api_port, log_level="info")


@data_app.command("manifest")
def data_manifest() -> None:
    """Ham veri için SHA-256 manifestini (yeniden) üretir."""
    manifest = data_commands.make_manifest(get_settings())
    typer.echo(f"{manifest['file_count']} dosya, {manifest['total_bytes']:,} bayt yazıldı.")


@data_app.command("verify")
def data_verify() -> None:
    """Veri klasörünün manifestle birebir aynı olup olmadığını kontrol eder."""
    report = data_commands.verify(get_settings())
    if report.ok:
        typer.echo("Tamam: veri klasörü manifestle birebir aynı.")
        return
    typer.echo(
        f"UYARI: eksik={len(report.missing)} fazla={len(report.extra)} "
        f"değişmiş={len(report.changed)}"
    )
    for label, items in (("eksik", report.missing), ("fazla", report.extra),
                         ("değişmiş", report.changed)):
        for item in items[:10]:
            typer.echo(f"  {label}: {item}")
    raise typer.Exit(code=1)


@data_app.command("coverage")
def data_coverage() -> None:
    """Çatlak/korozyon/deformasyon kapsam matrisini docs/data_coverage.md'ye yazar."""
    typer.echo(f"Yazıldı: {data_commands.make_coverage(get_settings())}")


@data_app.command("fixtures")
def data_fixtures() -> None:
    """Demo için küçük örnek görüntü kümesini demo/fixtures altına kopyalar."""
    entries = data_commands.make_fixtures(get_settings())
    typer.echo(f"{len(entries)} demo görüntüsü hazırlandı.")


@data_app.command("lock-split")
def data_lock_split(
    primary: str = typer.Option(..., help="Ana kategori (karar kaydındaki)"),
    secondary: list[str] = typer.Option([], help="İkincil kategoriler"),
    decision: str = typer.Option(..., help="Karar kaydı kimliği, ör. DEC-003"),
) -> None:
    """Split taslağını kilitler (split_v1). Kilitli split bir daha üzerine yazılmaz."""
    from adapt_vision.data.split_lock import lock_split

    settings = get_settings()
    locked = lock_split(data_commands.Paths(settings).split_draft, settings.locked_split_file,
                        decision, primary, tuple(secondary))
    typer.echo(f"Kilitlendi: {settings.locked_split_file.name} · özet "
               f"{locked['assignments_sha256'][:16]}… · ana kategori {primary}")


@data_app.command("export-final")
def data_export_final(
    to: str = typer.Option("", help="Hedef klasör (verilmezse ADAPT_FINAL_ROOT)"),
) -> None:
    """Final test görüntülerini proje DIŞINDAKİ değerlendirme alanına kopyalar."""
    from pathlib import Path

    from adapt_vision.data.final_export import export_final_test
    from adapt_vision.data.split_lock import load_locked_split

    settings = get_settings()
    target = Path(to) if to else settings.final_root
    if target is None:
        typer.echo("Hedef yok: --to verin ya da .env içinde ADAPT_FINAL_ROOT tanımlayın.")
        raise typer.Exit(code=1)
    manifest = export_final_test(load_locked_split(settings.locked_split_file),
                                 settings.raw_root / "mvtec_ad", target, settings.project_root)
    typer.echo(f"{manifest['file_count']} dosya kopyalandı → {target}")


@data_app.command("health")
def data_health(category: str = typer.Option("capsule", help="Kategori")) -> None:
    """Veri sağlığı taraması: bozuk dosya, boyut, kalite, yakın tekrar, split çakışması."""
    from adapt_vision.data.health import run_health
    from adapt_vision.data.split_guard import SplitGuard
    from adapt_vision.data.split_lock import load_locked_split
    from adapt_vision.files import write_json_atomic
    from adapt_vision.storage.db import make_engine, make_session_factory, session_scope
    from adapt_vision.storage.health_repo import save_health_run

    settings = get_settings()
    split = load_locked_split(settings.locked_split_file)
    report = run_health(SplitGuard(split, settings.raw_root / "mvtec_ad"), category)
    engine = make_engine(settings.database_url)
    with session_scope(make_session_factory(engine)) as session:
        run = save_health_run(session, report, split.assignments_hash)
        run_id = run.id
    engine.dispose()
    out = settings.project_root / "reports" / "health" / f"{category}_health.json"
    write_json_atomic({**report, "run_id": run_id}, out)
    summary = report["summary"]
    typer.echo(f"{category}: {summary['images_checked']} görüntü · sorunlar "
               f"{summary['issue_counts'] or 'yok'} · engelleyici {summary['blocking']} · "
               f"deney {'serbest' if summary['experiments_allowed'] else 'ENGELLİ'} → {out}")


@data_app.command("fault-injection")
def data_fault_injection(
    category: str = typer.Option("capsule", help="Kategori"),
    n: int = typer.Option(10, help="Kaynak görüntü sayısı"),
    seed: int = typer.Option(20261116, help="Seed"),
) -> None:
    """Kontrollü bozuk kopyalar üretip veri kontrollerinin yakalama oranını ölçer."""
    import random

    from adapt_vision.data.fault_injection import build_fixture, score_fixture
    from adapt_vision.data.split_guard import SplitGuard
    from adapt_vision.data.split_lock import load_locked_split
    from adapt_vision.files import write_json_atomic

    settings = get_settings()
    guard = SplitGuard(load_locked_split(settings.locked_split_file),
                       settings.raw_root / "mvtec_ad")
    pool = guard.research_paths(category, ("train",))
    sources = random.Random(seed).sample(pool, min(n, len(pool)))
    from PIL import Image

    with Image.open(sources[0]) as image:
        size = image.size
    from adapt_vision.data.phash import calibrate_threshold

    calibration = calibrate_threshold(pool)
    out_dir = settings.data_root / "derived" / "health_fixture" / category
    scores = score_fixture(build_fixture(sources, out_dir, seed), reference_size=size,
                           threshold=calibration["threshold"])
    out = settings.project_root / "reports" / "health" / f"{category}_fault_injection.json"
    write_json_atomic({"category": category, "sources": len(sources), "seed": seed,
                       "near_duplicate_calibration": calibration, "scores": scores}, out)
    for kind, value in scores.items():
        typer.echo(f"  {kind:15} {value}")


@data_app.command("split-draft")
def data_split_draft() -> None:
    """Grup bazlı split taslağını manifests/split_draft_v0.json'a yazar."""
    split = data_commands.make_split_draft(get_settings())
    for partition, counts in split["counts"].items():
        typer.echo(f"{partition:12} {sum(counts.values()):5d} görüntü")
