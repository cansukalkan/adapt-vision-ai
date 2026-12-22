"""``adapt`` komut satırı aracı.

Örnekler::

    uv run adapt data verify      # veri klasörü manifestle aynı mı?
    uv run adapt db upgrade       # veri tabanı şemasını güncelle
    uv run adapt db seed          # demo görüntülerini veri tabanına kaydet
    uv run adapt serve            # API + 3D ofis: http://127.0.0.1:8000
"""

from __future__ import annotations

import json
from pathlib import Path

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
    indexes = [paths.fixtures_index] + ([paths.gallery_index] if paths.gallery_index.is_file()
                                        else [])
    engine = make_engine(settings.database_url)
    inserted = skipped = 0
    with session_scope(make_session_factory(engine)) as session:
        for index_file in indexes:
            index = json.loads(index_file.read_text(encoding="utf-8"))
            report = seed_fixtures(session, index, data_commands.MVTEC_SOURCE)
            inserted, skipped = inserted + report.inserted, skipped + report.skipped
    engine.dispose()
    typer.echo(f"Eklenen: {inserted}, zaten vardı: {skipped}")


keys_app = typer.Typer(help="Ajan kimlik anahtarları (Ed25519, DEC-011 §7)", no_args_is_help=True)
app.add_typer(keys_app, name="keys")


@keys_app.command("init")
def keys_init() -> None:
    """Her ajan rolü için eksik anahtar çiftini üretir (var olanlara dokunmaz)."""
    from adapt_vision.domain.messages import load_permissions
    from adapt_vision.domain.security import KeyStore

    store = KeyStore()
    created = store.ensure(load_permissions())
    typer.echo(f"{len(created)} yeni anahtar · toplam {len(store.public_keys())} rol · "
               f"{store.keys_dir}")


@keys_app.command("list")
def keys_list() -> None:
    """Rollerin açık anahtar parmak izleri."""
    from adapt_vision.domain.security import KeyStore

    for role, entry in sorted(KeyStore().public_keys().items()):
        retired = f" · emekli {len(entry['retired'])}" if entry.get("retired") else ""
        typer.echo(f"{role:24} {entry['key_id']}{retired}")


@keys_app.command("rotate")
def keys_rotate(role: str = typer.Argument(..., help="Anahtarı yenilenecek rol")) -> None:
    """Rolün anahtarını yeniler; eski anahtarla imzalı mesajlar artık doğrulanmaz."""
    from adapt_vision.domain.security import KeyStore

    typer.echo(f"{role}: yeni anahtar {KeyStore().rotate(role)}")


session_app = typer.Typer(help="60 dakikalık çalışma oturumu", no_args_is_help=True)
experiment_app = typer.Typer(help="Deney kampanyaları", no_args_is_help=True)
app.add_typer(session_app, name="session")
app.add_typer(experiment_app, name="experiment")


def _db():
    from adapt_vision.storage.db import make_engine, make_session_factory

    engine = make_engine(get_settings().database_url)
    return engine, make_session_factory(engine)


def _print_status(status) -> None:
    if status is None:
        typer.echo("Açık oturum yok. Başlatmak için: adapt session start")
        return
    data = status.to_dict()
    typer.echo(f"{data['session_id']} · {data['status']} · "
               f"geçen {data['elapsed_seconds'] / 60:.1f} dk"
               f" · kalan {data['remaining_seconds'] / 60:.1f} dk · yeni iş "
               f"{'serbest' if data['can_start_new_work'] else 'YOK (55. dakika kuralı)'}")


@session_app.command("start")
def session_start(note: str = typer.Option("", help="Not")) -> None:
    """Yeni bir çalışma oturumu açar (en fazla 60 dakika)."""
    from adapt_vision.storage.db import session_scope
    from adapt_vision.storage.sessions_repo import start_session

    engine, factory = _db()
    with session_scope(factory) as session:
        _print_status(start_session(session, note or None))
    engine.dispose()


@session_app.command("status")
def session_status() -> None:
    """Açık oturumun durumunu gösterir."""
    from adapt_vision.storage.db import session_scope
    from adapt_vision.storage.sessions_repo import get_status

    engine, factory = _db()
    with session_scope(factory) as session:
        _print_status(get_status(session))
    engine.dispose()


@session_app.command("pause")
def session_pause() -> None:
    """Açık oturumu duraklatır (yeni iş başlamaz; çalışan aday biter)."""
    _session_action("pause_session")


@session_app.command("resume")
def session_resume() -> None:
    """Duraklatılmış oturumu sürdürür."""
    _session_action("resume_session")


@session_app.command("close")
def session_close() -> None:
    """Açık oturumu kapatır."""
    _session_action("close_session")


def _session_action(name: str) -> None:
    from adapt_vision.storage import sessions_repo
    from adapt_vision.storage.db import session_scope

    engine, factory = _db()
    with session_scope(factory) as session:
        current = sessions_repo.open_session(session)
        if current is None:
            typer.echo("Açık oturum yok.")
            raise typer.Exit(code=1)
        _print_status(getattr(sessions_repo, name)(session, current.id))
    engine.dispose()


@experiment_app.command("start")
def experiment_start(
    policy: str = typer.Option("rule", help="fixed (B0) | random (B1) | rule (B6)"),
    condition: str = typer.Option("clean", help="clean | illumination_s1 | blur_s1"),
    seed: int = typer.Option(0, help="Seed"),
    category: str = typer.Option("capsule", help="Kategori"),
) -> None:
    """Deney kampanyasını sıraya alır; ajan süreci (worker) çalıştırır."""
    from adapt_vision.experiments.policies import load_catalog
    from adapt_vision.storage.campaigns_repo import create_campaign
    from adapt_vision.storage.db import session_scope

    engine, factory = _db()
    with session_scope(factory) as session:
        campaign = create_campaign(session, policy=policy, category=category,
                                   condition=condition, seed=seed, catalog=load_catalog())
        typer.echo(f"Sıraya alındı: {campaign.id} ({policy} · {condition} · seed {seed})")
    engine.dispose()


@experiment_app.command("report")
def experiment_report(
    category: str = typer.Option("capsule", help="Kategori"),
    out: str = typer.Option("docs/results/pilot_s3_capsule.md", help="Çıktı dosyası"),
) -> None:
    """Tamamlanmış kampanyalardan pilot raporu yazar (yalnız dev_search sonuçları)."""
    from adapt_vision.experiments.report import render_markdown
    from adapt_vision.storage.campaigns_repo import campaign_view, list_campaigns
    from adapt_vision.storage.db import session_scope

    engine, factory = _db()
    with session_scope(factory) as session:
        views = [campaign_view(session, c, True) for c in list_campaigns(session, 200)]
    engine.dispose()
    target = get_settings().project_root / out
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_markdown(views, category), encoding="utf-8")
    typer.echo(f"Yazıldı: {target}")


PROTOCOL_OPTION = typer.Option("", "--protocol",
                               help="Protokol kimliği (boş = protocol_v1; ör. protocol_v2)")
protocol_app = typer.Typer(help="Ön kayıt protokolü (DEC-007)", no_args_is_help=True)
app.add_typer(protocol_app, name="protocol")


@experiment_app.command("calibrate-cost")
def experiment_calibrate_cost() -> None:
    """Nominal maliyet sabitlerini soğuk ölçümle belirler ve nominal bütçeyi protokole yazar."""
    from adapt_vision.execution.worker import analyzer_paths, make_campaign_tools
    from adapt_vision.experiments.cost import CostModel, calibrate
    from adapt_vision.experiments.evaluate import ModelConfig
    from adapt_vision.experiments.protocol import PROTOCOL_PATH, load_protocol
    from adapt_vision.files import write_json_atomic

    settings = get_settings()
    protocol = load_protocol()
    if protocol.get("frozen"):
        typer.echo("Protokol dondurulmuş; kalibrasyon değiştirilemez.")
        raise typer.Exit(code=1)
    engine, factory = _db()
    catalog, evaluator_for, _, _ = make_campaign_tools(settings, factory)
    paths = analyzer_paths(settings)
    probe = evaluator_for(protocol["category"], protocol["seeds"][0])
    images = probe.guard.research_paths(protocol["category"], ("train",))
    result = calibrate(images)
    target = settings.project_root / protocol["cost_calibration_file"]
    write_json_atomic(result, target)
    typer.echo(f"Yazıldı: {target}")
    for key, value in result["seconds_per_pass"].items():
        typer.echo(f"  geçiş başına {key:18} {value:.4f} sn")
    for key, value in result["search_seconds"].items():
        typer.echo(f"  arama        {key:18} {value:.4f} sn")
    probe.cost_model = CostModel.load(target)
    base = ModelConfig.from_dict(catalog.baseline)
    singles = {a.action_id: probe.nominal_cost(base.with_changes(a.changes), "clean")
               for a in catalog.actions}
    total = sum(c["nominal_seconds"] for c in singles.values())
    budget = round(total * protocol["budget"]["nominal_budget_fraction"], 1)
    protocol["budget"]["nominal_budget_seconds"] = budget
    protocol["budget"]["single_action_nominal_seconds"] = {
        k: v["nominal_seconds"] for k, v in singles.items()}
    write_json_atomic(protocol, PROTOCOL_PATH)
    for key, value in singles.items():
        typer.echo(f"  {key:24} {value['nominal_seconds']:7.1f} sn ({value['new_passes']} geçiş)")
    typer.echo(f"Altı eylemin toplamı {total:.1f} sn → nominal bütçe {budget} sn (protokole "
               "yazıldı).")
    engine.dispose()
    del paths


@experiment_app.command("priors")
def experiment_priors() -> None:
    """D-BADE ön bilgisi: pilot kategorilerde (ana kategori hariç) tek eylemli ölçümler."""
    from adapt_vision.execution.worker import make_campaign_tools
    from adapt_vision.experiments.dbade import DbadeParams, bucket_of, build_priors
    from adapt_vision.experiments.evaluate import ModelConfig
    from adapt_vision.experiments.protocol import load_protocol
    from adapt_vision.files import write_json_atomic

    settings = get_settings()
    protocol = load_protocol()
    if protocol.get("frozen"):
        typer.echo("Protokol dondurulmuş; prior tablosu değiştirilemez.")
        raise typer.Exit(code=1)
    params = DbadeParams.from_protocol(protocol["dbade"])
    engine, factory = _db()
    catalog, evaluator_for, quality_for, _ = make_campaign_tools(settings, factory)
    base = ModelConfig.from_dict(catalog.baseline)
    observations = []
    for category in protocol["prior_categories"]:
        if category == protocol["category"]:
            raise typer.BadParameter("Ana kategori prior kaynağı olamaz (DEC-007).")
        evaluator = evaluator_for(category, 0)
        for condition in protocol["conditions"]:
            signal = quality_for(category, catalog.conditions[condition]["transform"], 0)
            bucket = bucket_of(signal, params)
            start = evaluator.evaluate(base, condition)["auroc"]
            for action in catalog.actions:
                auroc = evaluator.evaluate(base.with_changes(action.changes), condition)["auroc"]
                observations.append({"category": category, "condition": condition,
                                     "bucket": bucket, "action_id": action.action_id,
                                     "baseline_auroc": round(start, 5),
                                     "auroc": round(auroc, 5), "delta": round(auroc - start, 5)})
                typer.echo(f"  {category:7} {condition:16} {bucket:9} {action.action_id:24} "
                           f"{auroc - start:+.4f}")
    table = build_priors(observations, params.sigma_floor)
    target = settings.project_root / protocol["priors_file"]
    write_json_atomic({"priors_id": "priors_v1", "table": table, "observations": observations,
                       "source": {"categories": protocol["prior_categories"],
                                  "excluded_category": protocol["category"],
                                  "partition": "dev_search", "bank_seed": "varsayılan",
                                  "note": "Başlangıç yapılandırmasından tek eylem; DEC-007."}},
                      target)
    typer.echo(f"Yazıldı: {target}")
    engine.dispose()


@protocol_app.command("status")
def protocol_status(protocol_id: str = PROTOCOL_OPTION) -> None:
    """Protokolün durumunu ve dondurulmuşsa bütünlüğünü gösterir."""
    from adapt_vision.experiments.protocol import load_protocol, protocol_path, verify

    protocol = load_protocol(protocol_path(protocol_id or None))
    typer.echo(f"{protocol['protocol_id']} · durum {protocol['status']} · nominal bütçe "
               f"{protocol['budget'].get('nominal_budget_seconds')} sn")
    if protocol.get("frozen"):
        problems = verify(protocol)
        typer.echo(f"Donduruldu: {protocol['frozen']['frozen_at']} · özet "
                   f"{protocol['frozen']['content_sha256'][:16]}…")
        typer.echo("Bütünlük: sağlam" if not problems else "BOZUK: " + " ".join(problems))
        if problems:
            raise typer.Exit(code=1)


@protocol_app.command("freeze")
def protocol_freeze(protocol_id: str = PROTOCOL_OPTION) -> None:
    """Protokolü dondurur. Bundan sonra protokol, kalibrasyon, prior ve katalog değiştirilemez."""
    from adapt_vision.data.split_lock import load_locked_split
    from adapt_vision.experiments.protocol import freeze, protocol_path

    split = load_locked_split(get_settings().locked_split_file)
    protocol = freeze(protocol_path(protocol_id or None), split_sha256=split.assignments_hash)
    typer.echo(f"Donduruldu: {protocol['frozen']['content_sha256']}")


@experiment_app.command("confirm")
def experiment_confirm(protocol_id: str = PROTOCOL_OPTION) -> None:
    """Matrisin incumbent'larını dev_confirm üzerinde BİR KEZ ölçer (DEC-007 Karar 5)."""
    from adapt_vision.execution.worker import make_campaign_tools
    from adapt_vision.experiments.confirm import run_confirmation
    from adapt_vision.experiments.protocol import protocol_path, require_frozen
    from adapt_vision.storage.db import session_scope

    path = protocol_path(protocol_id or None)
    protocol = require_frozen(path)
    engine, factory = _db()
    catalog, evaluator_for, _, _ = make_campaign_tools(get_settings(), factory, path)
    with session_scope(factory) as session:
        def progress(done: int, total: int) -> None:
            if done % 100 == 0 or done == total:
                typer.echo(f"dev_confirm: {done}/{total} ölçüm")

        rows = run_confirmation(session, protocol, catalog.baseline, evaluator_for, progress)
        typer.echo(f"dev_confirm ölçüldü: {len(rows)} satır. Bu komut bir daha çalışmaz.")
    engine.dispose()


@experiment_app.command("analyze")
def experiment_analyze(out: str = typer.Option("docs/results/s5_matrix", help="Çıktı öneki"),
                       protocol_id: str = PROTOCOL_OPTION,
                       ) -> None:
    """Ön kayıtlı analizi üretir: <önek>.md ve <önek>.json."""
    from adapt_vision.experiments.analysis import analyze, confirm_comparisons, render_markdown
    from adapt_vision.experiments.confirm import already_confirmed, confirmation_view
    from adapt_vision.experiments.protocol import protocol_path, require_frozen
    from adapt_vision.files import write_json_atomic
    from adapt_vision.storage.campaigns_repo import campaign_view, list_campaigns
    from adapt_vision.storage.db import session_scope

    protocol = require_frozen(protocol_path(protocol_id or None))
    engine, factory = _db()
    with session_scope(factory) as session:
        views = [campaign_view(session, c, True) for c in list_campaigns(session, 100_000)
                 if c.protocol_id == protocol["protocol_id"]]
        confirmation = (confirmation_view(session, protocol["protocol_id"])
                        if already_confirmed(session, protocol["protocol_id"]) else None)
    engine.dispose()
    report = analyze(views, protocol)
    report["confirm_comparisons"] = confirm_comparisons(report, confirmation, protocol)
    target = get_settings().project_root / out
    target.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic({**report, "confirmation": confirmation}, target.with_suffix(".json"))
    target.with_suffix(".md").write_text(render_markdown(report, confirmation, protocol),
                                         encoding="utf-8")
    typer.echo(f"Yazıldı: {target.with_suffix('.md')} "
               f"({report['completed_campaigns']}/{report['expected_campaigns']} kampanya)")


@experiment_app.command("reproduce")
def experiment_reproduce(out: str = typer.Option("releases/sprint-06/reproduce.json",
                                                 help="Sonuç dosyası")) -> None:
    """Her koşuldan bir kampanyanın incumbent'ını BOŞ önbellekle yeniden ölçer (AC-10)."""
    import json as _json

    from adapt_vision.data.split_guard import SplitGuard
    from adapt_vision.data.split_lock import load_locked_split
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.experiments.evaluate import CandidateEvaluator, ModelConfig
    from adapt_vision.experiments.policies import load_catalog
    from adapt_vision.experiments.protocol import require_frozen
    from adapt_vision.experiments.reproduce import choose_campaigns, reproduce
    from adapt_vision.files import write_json_atomic
    from adapt_vision.storage.campaigns_repo import campaign_view, list_campaigns
    from adapt_vision.storage.db import session_scope

    protocol = require_frozen()
    settings = get_settings()
    catalog = load_catalog()
    paths = analyzer_paths(settings)
    guard = SplitGuard(load_locked_split(paths.split_file), paths.raw_root)
    fixtures = _json.loads(paths.fixtures_file.read_text(encoding="utf-8"))
    excluded = {paths.raw_root / f["source_path"] for f in fixtures["fixtures"]}
    engine, factory = _db()
    with session_scope(factory) as session:
        views = [campaign_view(session, c, True) for c in list_campaigns(session, 1000)
                 if c.protocol_id == protocol["protocol_id"]]
    engine.dispose()
    chosen = choose_campaigns(views, protocol["conditions"])

    def evaluator_for(category, seed, cache):
        return CandidateEvaluator(guard, category, catalog.conditions, cache, excluded,
                                  seed=seed or None,
                                  baseline=ModelConfig.from_dict(catalog.baseline))

    report = reproduce(chosen, evaluator_for)
    target = settings.project_root / out
    target.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(report, target)
    for row in report["runs"]:
        typer.echo(f"  {row['campaign_id']} {row['policy']:12} {row['condition']:16} seed "
                   f"{row['seed']} · kayıtlı {row['recorded_auroc']:.6f} · yeniden "
                   f"{row['reproduced_auroc']:.6f} · fark {row['abs_difference']:.1e} · "
                   f"{row['cold_cache_features_computed']} özellik sıfırdan, "
                   f"{row['wall_seconds']} sn")
    typer.echo("YENİDEN ÜRETİM: " + ("GEÇTİ" if report["ok"] else "KALDI") + f" → {target}")
    if not report["ok"]:
        raise typer.Exit(code=1)


@experiment_app.command("matrix")
def experiment_matrix(limit: int = typer.Option(0, help="En fazla bu kadar kampanya (0 = hepsi)"),
                      protocol_id: str = PROTOCOL_OPTION,
                      ) -> None:
    """Ön kayıtlı matristeki eksik kampanyaları sıraya alır (dondurulmuş protokol şart)."""
    from adapt_vision.experiments.policies import load_catalog
    from adapt_vision.experiments.protocol import (
        catalog_file,
        categories,
        protocol_path,
        require_frozen,
    )
    from adapt_vision.storage.campaigns_repo import create_campaign, find_protocol_campaign
    from adapt_vision.storage.db import session_scope

    path = protocol_path(protocol_id or None)
    protocol = require_frozen(path)
    catalog = load_catalog(get_settings().project_root / catalog_file(protocol), path)
    products = categories(protocol)
    multi = len(products) > 1
    engine, factory = _db()
    queued = skipped = 0
    with session_scope(factory) as session:
        for seed in protocol["seeds"]:
            for category in products:
                for condition in protocol["conditions"]:
                    for policy in protocol["policies"]:
                        if find_protocol_campaign(session, protocol["protocol_id"], policy,
                                                  condition, seed,
                                                  category if multi else None) is not None:
                            skipped += 1
                            continue
                        if limit and queued >= limit:
                            continue
                        create_campaign(session, policy=policy, category=category,
                                        condition=condition, seed=seed, catalog=catalog,
                                        protocol_id=protocol["protocol_id"])
                        queued += 1
    cells = (len(products) * len(protocol["seeds"]) * len(protocol["conditions"])
             * len(protocol["policies"]))
    typer.echo(f"Sıraya alındı: {queued} · zaten var: {skipped} · toplam hücre: {cells}")
    engine.dispose()


@db_app.command("dark-copy")
def db_dark_copy(asset_id: str = typer.Argument(..., help="Ebeveyn görüntü kimliği"),
                 factor: float = typer.Option(0.12, help="Parlaklık çarpanı")) -> None:
    """Kontrollü karanlık kopya kaydeder (kalite rotasını göstermek için)."""
    from adapt_vision.storage.db import session_scope
    from adapt_vision.storage.repositories import register_dark_copy

    engine, factory = _db()
    with session_scope(factory) as session:
        asset = register_dark_copy(session, get_settings().project_root, asset_id, factor)
        typer.echo(f"Kaydedildi: {asset.id} ({asset.raw_uri})")
    engine.dispose()


model_app = typer.Typer(help="Muayene modeli sürümleri ve geri dönüş (AC-09)",
                        no_args_is_help=True)
app.add_typer(model_app, name="model")


def _analyzer_factory():
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.vision import registry
    from adapt_vision.vision.analyzer import Analyzer

    paths = analyzer_paths(get_settings())
    return lambda config: Analyzer(paths, registry.bank_config(config),
                                   registry.encoder_for(config))


@model_app.command("list")
def model_list() -> None:
    """Kayıtlı sürümler, etkin sürüm ve geçiş geçmişi."""
    from adapt_vision.vision import registry

    data = registry.load()
    for name, entry in data["versions"].items():
        mark = "●" if name == data["active"] else " "
        typer.echo(f"{mark} {name:6} {entry['note']} · {entry['config']}")
    for item in data["history"]:
        typer.echo(f"  {item['at']} {item['action']:9} {item['version']}"
                   + (f" (önceki {item['from']})" if item.get("from") else ""))


@model_app.command("register")
def model_register(version: str = typer.Argument(..., help="Sürüm adı, ör. v2"),
                   campaign: str = typer.Option("", help="Yapılandırması alınacak kampanya"),
                   note: str = typer.Option("", help="Açıklama")) -> None:
    """Sürüm kaydeder (bankaları kurar, özetlerini yazar). Kampanya yoksa varsayılan model."""
    from adapt_vision.experiments.evaluate import ModelConfig
    from adapt_vision.storage.db import session_scope
    from adapt_vision.storage.models import Campaign
    from adapt_vision.vision import registry

    config = ModelConfig()
    if campaign:
        engine, factory = _db()
        with session_scope(factory) as session:
            row = session.get(Campaign, campaign)
            if row is None:
                raise typer.BadParameter(f"Kampanya yok: {campaign}")
            config = ModelConfig.from_dict(row.incumbent.get("config") or {})
            note = note or f"{row.policy} · {row.condition} · seed {row.seed} incumbent'ı"
        engine.dispose()
    entry = registry.register(version, config, note or "Sprint 2 dondurulmuş muayene modeli",
                              _analyzer_factory())
    for category, bank in entry["banks"].items():
        typer.echo(f"  {category:8} banka {bank['bank_key']} · sha256 {bank['sha256'][:16]}…")
    typer.echo(f"Kaydedildi: {version}")


@model_app.command("promote")
def model_promote(version: str = typer.Argument(...)) -> None:
    """Sürümü etkin yapar (banka özetleri doğrulanınca). Worker yeniden başlatılmalıdır."""
    from adapt_vision.vision import registry

    result = registry.promote(version, _analyzer_factory())
    typer.echo(f"Etkin sürüm: {result['from']} → {result['to']} · özetler doğrulandı "
               f"({', '.join(result['checked'])}). Worker'ı yeniden başlatın.")


@model_app.command("rollback")
def model_rollback() -> None:
    """Önceki etkin sürüme hash doğrulamasıyla döner. Worker yeniden başlatılmalıdır."""
    from adapt_vision.vision import registry

    result = registry.rollback(_analyzer_factory())
    rebuilt = f"; yeniden kurulan: {', '.join(result['rebuilt'])}" if result["rebuilt"] else ""
    typer.echo(f"Geri dönüldü: {result['from']} → {result['to']} · özetler doğrulandı"
               f"{rebuilt}. Worker'ı yeniden başlatın.")


final_app = typer.Typer(help="Final değerlendirme: dondur ve BİR KEZ çalıştır (DEC-008)",
                        no_args_is_help=True)
app.add_typer(final_app, name="final")


def _final_root() -> Path:
    settings = get_settings()
    if settings.final_root is None:
        raise typer.BadParameter("ADAPT_FINAL_ROOT ayarı yok (final test alanı).")
    return Path(settings.final_root)


@final_app.command("freeze")
def final_freeze() -> None:
    """Final paketini (değerlendirilecek bütün maddeler) final açılmadan dondurur."""
    from adapt_vision.evaluation.final import PACKAGE_PATH, build_package, freeze_package
    from adapt_vision.experiments.policies import load_catalog
    from adapt_vision.experiments.protocol import require_frozen
    from adapt_vision.files import sha256_file
    from adapt_vision.storage.campaigns_repo import campaign_view, list_campaigns
    from adapt_vision.storage.db import session_scope

    protocol = require_frozen()
    engine, factory = _db()
    with session_scope(factory) as session:
        views = [campaign_view(session, c, False) | {"incumbent_config": c.incumbent.get("config")}
                 for c in list_campaigns(session, 1000)]
    engine.dispose()
    manifest_sha = sha256_file(_final_root() / "final_manifest.json")
    package = freeze_package(build_package(protocol, views, load_catalog().baseline,
                                           manifest_sha))
    kinds = {}
    for item in package["items"]:
        kinds[item["kind"]] = kinds.get(item["kind"], 0) + 1
    typer.echo(f"Donduruldu: {PACKAGE_PATH} · {len(package['items'])} madde {kinds} · özet "
               f"{package['frozen']['content_sha256'][:16]}… — commit etmeden çalıştırmayın.")


@final_app.command("run")
def final_run(once: bool = typer.Option(False, "--once",
                                        help="Bunun tek seferlik olduğunu onaylıyorum")) -> None:
    """Dondurulmuş paketi final test üzerinde BİR KEZ ölçer. İkinci çalıştırma reddedilir."""
    import json as _json
    import subprocess

    from adapt_vision.data.split_guard import SplitGuard
    from adapt_vision.data.split_lock import load_locked_split
    from adapt_vision.evaluation.final import (
        FinalScorer,
        load_frozen_package,
        run_once,
        verify_final_files,
    )
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.experiments.policies import load_catalog
    from adapt_vision.experiments.protocol import require_frozen
    from adapt_vision.files import sha256_file, write_json_atomic
    from adapt_vision.vision import registry
    from adapt_vision.vision.classic import ClassicEncoder

    if not once:
        typer.echo("Final test yalnız bir kez açılır. Onaylıyorsanız: adapt final run --once")
        raise typer.Exit(code=2)
    settings = get_settings()
    protocol = require_frozen()
    package = load_frozen_package()
    if package["protocol_sha256"] != protocol["frozen"]["content_sha256"]:
        raise typer.BadParameter("Final paketi başka bir protokole ait.")
    dirty = subprocess.run(["git", "status", "--porcelain", "configs/protocol"],
                           cwd=settings.project_root, capture_output=True, text=True).stdout
    if dirty.strip():
        typer.echo("configs/protocol altında commit edilmemiş değişiklik var; önce commit edin.")
        raise typer.Exit(code=1)
    final_root = _final_root()
    if sha256_file(final_root / "final_manifest.json") != package["final_manifest_sha256"]:
        raise typer.BadParameter("final_manifest.json paket dondurulduktan sonra değişmiş.")
    manifest = _json.loads((final_root / "final_manifest.json").read_text(encoding="utf-8"))
    categories = {i["category"] for i in package["items"]}
    checked = verify_final_files(final_root, manifest, categories)
    typer.echo(f"Final dosyaları doğrulandı: {checked} dosya ({', '.join(sorted(categories))}).")
    paths = analyzer_paths(settings)
    split = load_locked_split(paths.split_file)
    if split.assignments_hash != package["split_sha256"]:
        raise typer.BadParameter("Kilitli split paketle uyuşmuyor.")
    guard = SplitGuard(split, paths.raw_root)
    fixtures = _json.loads(paths.fixtures_file.read_text(encoding="utf-8"))
    excluded = {paths.raw_root / f["source_path"] for f in fixtures["fixtures"]}

    def entries_for(category):
        return sorted((rel, entry) for rel, entry in split.by_path.items()
                      if entry["split"] == "final_test" and rel.startswith(f"{category}/test/"))

    def train_for(category):
        return [p for p in guard.research_paths(category, ("train",)) if p not in excluded]

    def encoder_for(model, config):
        return ClassicEncoder() if model == "classic" else registry.encoder_for(config)

    scorer = FinalScorer(final_root, entries_for, train_for, load_catalog().conditions,
                         paths.cache_dir, encoder_for)
    engine, factory = _db()
    report = run_once(factory, package, scorer, progress=typer.echo)
    engine.dispose()
    out = settings.project_root / "docs" / "results" / "final_v1_raw.json"
    write_json_atomic(report, out)
    typer.echo(f"Final değerlendirme bitti: {report['run_id']} → {out}")


def _v3_context():
    """v3 finali için ortak parçalar: analizci ve kodlayıcı (banka yalnız train)."""
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.vision.analyzer import Analyzer
    from adapt_vision.vision.patchcore import CANDIDATES, PatchCoreEncoder

    settings = get_settings()
    analyzer = Analyzer(analyzer_paths(settings))
    return settings, analyzer, PatchCoreEncoder(CANDIDATES["pc256"])


@final_app.command("v3-freeze")
def final_v3_freeze() -> None:
    """DEC-010 v3 final paketini (vida, hap, ahşap) final açılmadan dondurur."""
    import json as _json
    import subprocess

    from adapt_vision.evaluation.final import freeze_package
    from adapt_vision.evaluation.final_v3 import CATEGORIES_V3, PACKAGE_V3_PATH, build_package_v3
    from adapt_vision.files import sha256_file
    from adapt_vision.vision.patchcore import fit

    settings, analyzer, encoder = _v3_context()
    search = _json.loads((settings.project_root / "reports" / "model_search" /
                          "v3_search.json").read_text(encoding="utf-8"))
    keys = {}
    for category in CATEGORIES_V3:
        train = analyzer.train_paths(category)
        keys[("pc256", category)] = fit(category, train, encoder, analyzer.paths.cache_dir
                                        ).meta["key"]
        keys[("v1", category)] = analyzer.bank_for(category).meta["key"]
    commit = subprocess.run(["git", "log", "-1", "--format=%h", "--",
                             "docs/decisions/DEC-010-inspection-model-v3-preregistration.md"],
                            cwd=settings.project_root, capture_output=True, text=True
                            ).stdout.strip()
    package = build_package_v3(search, keys, analyzer.guard.split.assignments_hash,
                               sha256_file(_final_root() / "final_manifest.json"), commit)
    package = freeze_package(package, PACKAGE_V3_PATH)
    typer.echo(f"Donduruldu: {PACKAGE_V3_PATH} · {len(package['items'])} madde · özet "
               f"{package['frozen']['content_sha256'][:16]}… — commit etmeden çalıştırmayın.")


@final_app.command("v3-run")
def final_v3_run(once: bool = typer.Option(False, "--once",
                                           help="Bunun tek seferlik olduğunu onaylıyorum")) -> None:
    """v3 paketini vida/hap/ahşap final testinde BİR KEZ ölçer (DEC-010)."""
    import json as _json
    import subprocess

    from adapt_vision.evaluation.final import load_frozen_package, run_once, verify_final_files
    from adapt_vision.evaluation.final_v3 import PACKAGE_V3_PATH, V3FinalScorer
    from adapt_vision.files import sha256_file, write_json_atomic
    from adapt_vision.vision.bank import cached_features
    from adapt_vision.vision.patchcore import features_for, fit

    if not once:
        typer.echo("Final test yalnız bir kez açılır. Onaylıyorsanız: adapt final v3-run --once")
        raise typer.Exit(code=2)
    settings, analyzer, encoder = _v3_context()
    package = load_frozen_package(PACKAGE_V3_PATH)
    dirty = subprocess.run(["git", "status", "--porcelain", "configs/protocol"],
                           cwd=settings.project_root, capture_output=True, text=True).stdout
    if dirty.strip():
        typer.echo("configs/protocol altında commit edilmemiş değişiklik var; önce commit edin.")
        raise typer.Exit(code=1)
    final_root = _final_root()
    if sha256_file(final_root / "final_manifest.json") != package["final_manifest_sha256"]:
        raise typer.BadParameter("final_manifest.json paket dondurulduktan sonra değişmiş.")
    manifest = _json.loads((final_root / "final_manifest.json").read_text(encoding="utf-8"))
    categories = {i["category"] for i in package["items"]}
    checked = verify_final_files(final_root, manifest, categories)
    typer.echo(f"Final dosyaları doğrulandı: {checked} dosya ({', '.join(sorted(categories))}).")
    split = analyzer.guard.split
    if split.assignments_hash != package["split_sha256"]:
        raise typer.BadParameter("Kilitli split paketle uyuşmuyor.")
    final_cache = final_root / "cache"  # final özellikleri proje dışında kalır

    def entries_for(category):
        return sorted((rel, entry) for rel, entry in split.by_path.items()
                      if entry["split"] == "final_test" and rel.startswith(f"{category}/test/"))

    def model_for(model, category):
        if model == "pc256":
            pc = fit(category, analyzer.train_paths(category), encoder, analyzer.paths.cache_dir)
            return (lambda path: pc.score(features_for(encoder, path, final_cache))[0],
                    pc.meta["key"])
        bank = analyzer.bank_for(category)
        return (lambda path: bank.score(cached_features(analyzer.encoder, path, final_cache))[0],
                bank.meta["key"])

    scorer = V3FinalScorer(final_root, entries_for, model_for)
    engine, factory = _db()
    report = run_once(factory, package, scorer, progress=typer.echo)
    engine.dispose()
    out = settings.project_root / "docs" / "results" / "final_v3_raw.json"
    write_json_atomic(report, out)
    typer.echo(f"v3 final değerlendirmesi bitti: {report['run_id']} → {out}")


@final_app.command("v4-freeze")
def final_v4_freeze() -> None:
    """DEC-013 final paketini (9 yeni ürün, v3) final açılmadan dondurur."""
    import json as _json
    import subprocess

    from adapt_vision.evaluation.final import freeze_package
    from adapt_vision.evaluation.final_v4 import CATEGORIES_V4, PACKAGE_V4_PATH, build_package_v4
    from adapt_vision.files import sha256_file
    from adapt_vision.vision.patchcore import fit

    settings, analyzer, encoder = _v3_context()
    dev = _json.loads((settings.project_root / "reports" / "model_search" /
                       "v4_dev.json").read_text(encoding="utf-8"))
    keys = {c: fit(c, analyzer.train_paths(c), encoder, analyzer.paths.cache_dir).meta["key"]
            for c in CATEGORIES_V4}
    commit = subprocess.run(["git", "log", "-1", "--format=%h", "--",
                             "docs/decisions/DEC-013-final-v4-nine-categories-preregistration.md"],
                            cwd=settings.project_root, capture_output=True, text=True
                            ).stdout.strip()
    package = build_package_v4(dev, keys, analyzer.guard.split.assignments_hash,
                               sha256_file(_final_root() / "final_manifest.json"), commit)
    package = freeze_package(package, PACKAGE_V4_PATH)
    typer.echo(f"Donduruldu: {PACKAGE_V4_PATH} · {len(package['items'])} madde · özet "
               f"{package['frozen']['content_sha256'][:16]}… — commit etmeden çalıştırmayın.")


def _run_v3_final_package(package_path: Path, out_name: str, label: str) -> None:
    """Dondurulmuş bir v3 final paketini final testte BİR KEZ ölçer (v4 ve v5 ortak)."""
    import json as _json
    import subprocess

    from adapt_vision.evaluation.final import load_frozen_package, run_once, verify_final_files
    from adapt_vision.evaluation.final_v3 import V3FinalScorer
    from adapt_vision.files import sha256_file, write_json_atomic
    from adapt_vision.vision.patchcore import features_for, fit

    settings, analyzer, encoder = _v3_context()
    package = load_frozen_package(package_path)
    dirty = subprocess.run(["git", "status", "--porcelain", "configs/protocol"],
                           cwd=settings.project_root, capture_output=True, text=True).stdout
    if dirty.strip():
        typer.echo("configs/protocol altında commit edilmemiş değişiklik var; önce commit edin.")
        raise typer.Exit(code=1)
    final_root = _final_root()
    if sha256_file(final_root / "final_manifest.json") != package["final_manifest_sha256"]:
        raise typer.BadParameter("final_manifest.json paket dondurulduktan sonra değişmiş.")
    manifest = _json.loads((final_root / "final_manifest.json").read_text(encoding="utf-8"))
    categories = {i["category"] for i in package["items"]}
    checked = verify_final_files(final_root, manifest, categories)
    typer.echo(f"Final dosyaları doğrulandı: {checked} dosya ({', '.join(sorted(categories))}).")
    split = analyzer.guard.split
    if split.assignments_hash != package["split_sha256"]:
        raise typer.BadParameter("Kilitli split paketle uyuşmuyor.")
    final_cache = final_root / "cache"

    def entries_for(category):
        return sorted((rel, entry) for rel, entry in split.by_path.items()
                      if entry["split"] == "final_test" and rel.startswith(f"{category}/test/"))

    def model_for(model, category):
        pc = fit(category, analyzer.train_paths(category), encoder, analyzer.paths.cache_dir)
        return (lambda path: pc.score(features_for(encoder, path, final_cache))[0],
                pc.meta["key"])

    scorer = V3FinalScorer(final_root, entries_for, model_for)
    engine, factory = _db()
    report = run_once(factory, package, scorer, progress=typer.echo)
    engine.dispose()
    out = settings.project_root / "docs" / "results" / out_name
    write_json_atomic(report, out)
    typer.echo(f"{label} final değerlendirmesi bitti: {report['run_id']} → {out}")


@final_app.command("v4-run")
def final_v4_run(once: bool = typer.Option(False, "--once",
                                           help="Bunun tek seferlik olduğunu onaylıyorum")) -> None:
    """DEC-013 paketini 9 ürünün final testinde BİR KEZ ölçer."""
    from adapt_vision.evaluation.final_v4 import PACKAGE_V4_PATH

    if not once:
        typer.echo("Final test yalnız bir kez açılır. Onaylıyorsanız: adapt final v4-run --once")
        raise typer.Exit(code=2)
    _run_v3_final_package(PACKAGE_V4_PATH, "final_v4_raw.json", "v4")


@final_app.command("v5-freeze")
def final_v5_freeze() -> None:
    """DEC-014 final paketini (kapsül, fayans, fermuar; v3) final açılmadan dondurur."""
    import json as _json
    import subprocess

    from adapt_vision.evaluation.final import freeze_package
    from adapt_vision.evaluation.final_v5 import CATEGORIES_V5, PACKAGE_V5_PATH, build_package_v5
    from adapt_vision.files import sha256_file
    from adapt_vision.vision.patchcore import fit

    settings, analyzer, encoder = _v3_context()
    search = _json.loads((settings.project_root / "reports" / "model_search" /
                          "v3_search.json").read_text(encoding="utf-8"))
    keys = {c: fit(c, analyzer.train_paths(c), encoder, analyzer.paths.cache_dir).meta["key"]
            for c in CATEGORIES_V5}
    commit = subprocess.run(["git", "log", "-1", "--format=%h", "--",
                             "docs/decisions/DEC-014-final-v5-capsule-tile-zipper-v3-preregistration.md"],
                            cwd=settings.project_root, capture_output=True, text=True
                            ).stdout.strip()
    if not commit:
        typer.echo("DEC-014 ön kaydı commit edilmemiş; önce commit edin.")
        raise typer.Exit(code=1)
    package = build_package_v5(search, keys, analyzer.guard.split.assignments_hash,
                               sha256_file(_final_root() / "final_manifest.json"), commit)
    package = freeze_package(package, PACKAGE_V5_PATH)
    typer.echo(f"Donduruldu: {PACKAGE_V5_PATH} · {len(package['items'])} madde · özet "
               f"{package['frozen']['content_sha256'][:16]}… — commit etmeden çalıştırmayın.")


@final_app.command("v5-run")
def final_v5_run(once: bool = typer.Option(False, "--once",
                                           help="Bunun tek seferlik olduğunu onaylıyorum")) -> None:
    """DEC-014 paketini kapsül, fayans ve fermuarın final testinde BİR KEZ ölçer."""
    from adapt_vision.evaluation.final_v5 import PACKAGE_V5_PATH

    if not once:
        typer.echo("Final test yalnız bir kez açılır. Onaylıyorsanız: adapt final v5-run --once")
        raise typer.Exit(code=2)
    _run_v3_final_package(PACKAGE_V5_PATH, "final_v5_raw.json", "v5")


@final_app.command("report")
def final_report() -> None:
    """Final sonuçlarının ön kayıtlı analizini yazar (docs/results/final_v1.md/.json)."""
    from adapt_vision.evaluation.final import analyze_final, load_frozen_package
    from adapt_vision.evaluation.final_report import render_final
    from adapt_vision.experiments.analysis import analyze
    from adapt_vision.experiments.protocol import require_frozen
    from adapt_vision.files import write_json_atomic
    from adapt_vision.storage.campaigns_repo import campaign_view, list_campaigns
    from adapt_vision.storage.db import session_scope
    from adapt_vision.storage.models import FinalRun

    protocol = require_frozen()
    package = load_frozen_package()
    engine, factory = _db()
    with session_scope(factory) as session:
        row = session.query(FinalRun).filter_by(
            package_sha256=package["frozen"]["content_sha256"]).one()
        status, results = row.status, row.results
        views = [campaign_view(session, c, True) for c in list_campaigns(session, 1000)
                 if c.protocol_id == protocol["protocol_id"]]
    engine.dispose()
    if status != "completed":
        typer.echo(f"Final çalışması tamamlanmamış: {status}")
        raise typer.Exit(code=1)
    dev = {c["campaign_id"]: c for c in analyze(views, protocol)["cells"]}
    analysis = analyze_final(package, results["items"], dev)
    root = get_settings().project_root / "docs" / "results"
    write_json_atomic(analysis, root / "final_v1.json")
    (root / "final_v1.md").write_text(render_final(analysis, package, protocol),
                                      encoding="utf-8")
    typer.echo(f"Yazıldı: {root / 'final_v1.md'}")


backup_app = typer.Typer(help="Yedek alma ve geri yükleme doğrulaması", no_args_is_help=True)
app.add_typer(backup_app, name="backup")


def _db_identity() -> tuple[str, str, str]:
    from sqlalchemy.engine import make_url

    url = get_settings().database_url
    parsed = make_url(url)
    return url, parsed.database or "adapt", parsed.username or "adapt"


@backup_app.command("create")
def backup_create() -> None:
    """Veri tabanı dökümü + dosya özetleri + özet: backups/<zaman>/ (git dışı)."""
    from adapt_vision.storage.backup import create_backup

    settings = get_settings()
    url, name, user = _db_identity()
    target = create_backup(settings.project_root, url, name, user,
                           settings.project_root / "backups")
    typer.echo(f"Yedek alındı: {target}")


@backup_app.command("verify")
def backup_verify(
    backup: str = typer.Argument("", help="Yedek klasörü adı; boşsa en yenisi"),
    case_id: str = typer.Option("", help="Açılacak örnek vaka; boşsa ilk vaka"),
) -> None:
    """Yedeği geçici boş bir veri tabanına geri yükler, karşılaştırır, geçiciyi siler."""
    from sqlalchemy import text

    from adapt_vision.storage.backup import verify_backup

    settings = get_settings()
    root = settings.project_root / "backups"
    folders = sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else []
    target = root / backup if backup else (folders[-1] if folders else None)
    if target is None or not target.is_dir():
        typer.echo("Yedek bulunamadı. Önce: adapt backup create")
        raise typer.Exit(code=1)
    url, _, user = _db_identity()
    if not case_id:
        engine, _ = _db()
        with engine.connect() as connection:
            case_id = connection.execute(text(
                "SELECT id FROM cases ORDER BY created_at LIMIT 1")).scalar() or ""
        engine.dispose()
    report = verify_backup(settings.project_root, target, url, user, case_id or None)
    for name, ok in report["checks"].items():
        typer.echo(f"  {'✓' if ok else '✗'} {name}")
    typer.echo("GERİ YÜKLEME DOĞRULANDI" if report["ok"] else "GERİ YÜKLEME BAŞARISIZ")
    if not report["ok"]:
        raise typer.Exit(code=1)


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
    import logging

    from adapt_vision.execution.worker import Worker
    from adapt_vision.logging_setup import configure_logging

    settings = get_settings()
    configure_logging(settings.log_format)
    log = (logging.getLogger("adapt.worker").info if settings.log_format == "json"
           else typer.echo)
    Worker(settings, log=log).run(once=once)


@app.command("serve")
def serve() -> None:
    """API'yi ve 3D ofisi başlatır (yalnız bu bilgisayardan erişilir)."""
    import uvicorn

    from adapt_vision.logging_setup import configure_logging

    settings = get_settings()
    configure_logging(settings.log_format)
    typer.echo(f"Ofis adresi: http://{settings.api_host}:{settings.api_port}  (durdurmak: Ctrl+C)")
    uvicorn.run("adapt_vision.interfaces.api:create_app", factory=True, host=settings.api_host,
                port=settings.api_port, log_level="info")


contracts_app = typer.Typer(help="Veri sözleşmeleri (JSON Schema, DEC-011 §6)",
                            no_args_is_help=True)
app.add_typer(contracts_app, name="contracts")


@contracts_app.command("export")
def contracts_export() -> None:
    """Ajan ve API şemalarını contracts/ altına JSON Schema olarak yazar."""
    from adapt_vision.domain.contracts import CONTRACTS_DIR, export

    index = export()
    typer.echo(f"{len(index['contracts'])} sözleşme → {CONTRACTS_DIR}")


@contracts_app.command("check")
def contracts_check() -> None:
    """Koddaki şemalar dışa aktarılmış sözleşmelerle aynı mı?"""
    from adapt_vision.domain.contracts import check

    problems = check()
    for problem in problems:
        typer.echo(f"✕ {problem}")
    if problems:
        raise typer.Exit(code=1)
    typer.echo("Sözleşmeler kodla aynı.")


@app.command("mcp")
def mcp_serve(api: str = typer.Option("http://127.0.0.1:8000", help="ADAPT API adresi")) -> None:
    """MCP sunucusu (stdio): araçları MCP istemcilerine açar (DEC-011 §1)."""
    from adapt_vision.interfaces.mcp_server import run_stdio

    run_stdio(api)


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


@data_app.command("gallery")
def data_gallery() -> None:
    """Vaka galerisini (dev_search test görüntüleri) demo/gallery altına kopyalar."""
    entries = data_commands.make_gallery(get_settings())
    by_cat: dict[str, int] = {}
    for entry in entries:
        by_cat[entry["category"]] = by_cat.get(entry["category"], 0) + 1
    typer.echo(f"{len(entries)} galeri görüntüsü hazırlandı: {by_cat}")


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
