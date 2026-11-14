"""`adapt` komut satırı arayüzü (needs §17)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any

import typer

from adapt_vision.config import Settings
from adapt_vision.data.bundle import build_research_bundle
from adapt_vision.data.dedup import find_duplicates, suggest_thresholds
from adapt_vision.data.ingest_mvtec import ingest_mvtec
from adapt_vision.data.mvtec_scan import coverage_markdown, scan_mvtec
from adapt_vision.data.pipeline import PrepareConfig, prepare_mvtec
from adapt_vision.data.validate import validate_index
from adapt_vision.execution.environment import capture_environment
from adapt_vision.storage.events import EventLog
from adapt_vision.storage.metadata import MetadataStore

CategoriesOpt = Annotated[str, typer.Option(help="Virgülle ayrılmış kategoriler")]
ArchiveOpt = Annotated[str, typer.Option(help="Kaynak arşivin SHA-256 değeri")]
AcquiredOpt = Annotated[str, typer.Option(help="Edinim zamanı, ISO 8601 + saat dilimi")]

def parse_thresholds(text: str) -> int | dict[str, int]:
    """'4' → 4; 'tile=25,capsule=4' → {'tile': 25, 'capsule': 4}."""
    if "=" not in text:
        return int(text)
    pairs = (item.split("=", 1) for item in text.split(",") if item.strip())
    return {key.strip(): int(value) for key, value in pairs}


def parse_budget(items: list[str]) -> dict[str, float]:
    """`anahtar=değer` listesini bütçe vektörüne çevirir (needs §11.2)."""
    budget: dict[str, float] = {}
    for item in items:
        key, sep, value = item.partition("=")
        if not sep:
            raise ValueError(f"bütçe 'anahtar=değer' biçiminde olmalı: {item}")
        budget[key.strip()] = float(value)
    return budget


app = typer.Typer(help="ADAPT-Vision AI komut satırı", no_args_is_help=True)


@app.callback()
def main() -> None:
    """ADAPT-Vision AI araçları."""


@app.command("scan-mvtec")
def scan_mvtec_cmd(
    root: Annotated[Path, typer.Argument(help="MVTec AD kök dizini")],
    out: Annotated[Path | None, typer.Option(help="Markdown rapor yolu")] = None,
) -> None:
    """Kategori/kusur/maske kapsam raporu üretir (kategori seçimi için)."""
    try:
        stats = scan_mvtec(root)
    except FileNotFoundError as exc:
        typer.echo(f"Hata: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    report = coverage_markdown(stats)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
    typer.echo(report)


@app.command("env")
def env_cmd(
    out: Annotated[Path | None, typer.Option(help="JSON çıktı yolu")] = None,
) -> None:
    """Yeniden üretim için ortam bilgisini kaydeder (NFR-01)."""
    text = json.dumps(capture_environment(), indent=2, ensure_ascii=False)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    typer.echo(text)


@app.command("dedup-stats")
def dedup_stats_cmd(
    categories: CategoriesOpt, archive_sha256: ArchiveOpt, acquired_at: AcquiredOpt
) -> None:
    """Eşik seçimi için kategori bazında en yakın komşu dHash mesafeleri (model sonucu yok)."""
    settings = Settings.from_env()
    with MetadataStore(settings.metadata_db) as store:
        ing = ingest_mvtec(settings, store, EventLog(settings.events_path),
                           categories.split(","), archive_sha256=archive_sha256,
                           acquired_at=datetime.fromisoformat(acquired_at), trace_id="dedup_stats")
    val = validate_index(settings.raw_dir, ing.index)
    dup = find_duplicates(settings.raw_dir, ing.index, max_distance=0, exclude=val.quarantined)
    stats = dup.groups.groupby("category").nn_distance.describe(
        percentiles=[0.01, 0.05, 0.1, 0.5])
    typer.echo(stats.to_markdown())
    suggested = suggest_thresholds(dup.groups)
    typer.echo("")
    typer.echo("DEC-002 önerilen eşikler (0,25 × medyan): "
               + ",".join(f"{k}={v}" for k, v in sorted(suggested.items())))


@app.command("prepare")
def prepare_cmd(
    categories: CategoriesOpt,
    archive_sha256: ArchiveOpt,
    acquired_at: AcquiredOpt,
    seed: Annotated[int, typer.Option(help="Split tohumu")],
    max_distance: Annotated[
        str, typer.Option(help="dHash eşiği: '4' veya 'tile=25,capsule=4' (DEC-002)")
    ],
    split_id: Annotated[str, typer.Option(help="Kilitlenecek split kimliği")],
) -> None:
    """Alım → doğrulama → tekrar → split kilidi → araştırma sürümü (needs §6.1)."""
    settings = Settings.from_env()
    config = PrepareConfig(categories=tuple(categories.split(",")), archive_sha256=archive_sha256,
                           acquired_at=datetime.fromisoformat(acquired_at), seed=seed,
                           max_distance=parse_thresholds(max_distance), split_id=split_id)
    summary = prepare_mvtec(settings, config, trace_id=f"prepare_{split_id}",
                            now=datetime.now(UTC))
    typer.echo((summary.report_dir / "summary.md").read_text(encoding="utf-8"))


@app.command("bundle")
def bundle_cmd(split_id: Annotated[str, typer.Option(help="Kilitli split kimliği")]) -> None:
    """Colab için final test içermeyen araştırma paketi (zip) üretir."""
    typer.echo(str(build_research_bundle(Settings.from_env(), split_id)))


@app.command("baseline")
def baseline_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    category: Annotated[str, typer.Option(help="Kategori")],
    out: Annotated[Path, typer.Option(help="Çıktı dizini")],
    seed: Annotated[int, typer.Option(help="Model tohumu")] = 0,
) -> None:
    """PatchCore baseline'ı: train'de fit, dev_search'te değerlendirme (vision extra gerekir)."""
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.execution.baseline import run_baseline
    from adapt_vision.vision.patchcore import PatchCoreConfig

    metrics = run_baseline(open_bundle(bundle_dir), category=category, config=PatchCoreConfig(),
                           seed=seed, out_dir=out)
    keys = ("category", "image_auroc", "n_pos", "n_neg", "fit_seconds", "predict_seconds")
    typer.echo(json.dumps({k: metrics[k] for k in keys}, indent=2, ensure_ascii=False))


@app.command("experiment")
def experiment_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    category: Annotated[str, typer.Option(help="Kategori")],
    family: Annotated[str, typer.Option(help="patchcore | efficientad | classic")],
    out: Annotated[Path, typer.Option(help="Çıktı dizini")],
    seed: Annotated[int, typer.Option(help="Model tohumu")] = 0,
    dev_corruptions: Annotated[bool, typer.Option(help="6 dev bozulma koşulu")] = True,
    teacher_dir: Annotated[Path | None, typer.Option(help="EfficientAD teacher dizini")] = None,
    penalty_dir: Annotated[Path | None, typer.Option(help="Imagenette ceza görüntüleri")] = None,
) -> None:
    """Tek deney: train'de fit, dev_search'te temiz + dev bozulma koşulları (needs §12.2)."""
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.data.corruptions import dev_conditions
    from adapt_vision.execution.catalog import initial_config
    from adapt_vision.execution.experiment import ModelAssets, image_files, run_experiment

    if family not in ("patchcore", "efficientad", "classic"):
        raise typer.BadParameter(f"bilinmeyen aile: {family}")
    assets = ModelAssets(teacher_dir=teacher_dir,
                         penalty_paths=tuple(image_files(penalty_dir)) if penalty_dir else ())
    m = run_experiment(open_bundle(bundle_dir), category=category, config=initial_config(family),
                       seed=seed, out_dir=out, assets=assets,
                       conditions=dev_conditions() if dev_corruptions else ())
    summary = {"category": m["category"], "family": m["family"],
               "conditions": list(m["results"]),
               "image_auroc": {n: r.get("image_auroc") for n, r in m["results"].items()},
               "resources": {k: m["resources"][k]
                             for k in ("device", "gpu_seconds", "cpu_seconds", "wall_seconds")}}
    typer.echo(json.dumps(summary, indent=2, ensure_ascii=False))


@app.command("feasibility")
def feasibility_cmd(
    pilot_csv: Annotated[Path, typer.Option(help="run_pilot çıktısı pilot_costs.csv")],
) -> None:
    """Deney matrisi fizibilitesi: koşu başına GPU-saat ve bütçe uyumu (S3 çıkış kapısı)."""
    import pandas as pd

    from adapt_vision.evaluation.feasibility import MatrixSpec, estimate_matrix

    typer.echo(estimate_matrix(pd.read_csv(pilot_csv), MatrixSpec()).to_markdown(index=False))


@app.command("freeze-catalog")
def freeze_catalog_cmd(
    pilot_csv: Annotated[Path, typer.Option(help="run_pilot çıktısı pilot_costs.csv")],
    out: Annotated[Path, typer.Option(help="Dondurulmuş katalog JSON yolu")],
    pilot_ref: Annotated[str, typer.Option(help="Pilot koşusu kimliği")],
    family: Annotated[list[str] | None, typer.Option(
        help="Arama ailesi (tekrarlanabilir); verilmezse tüm aileler")] = None,
) -> None:
    """Eylem kataloğu v1'i pilot maliyetiyle dondurur ve SHA-256'sını yazdırır (DEC-003)."""
    import pandas as pd

    from adapt_vision.execution.catalog import build_catalog, catalog_sha256
    from adapt_vision.execution.pilot import freeze_from_pilot
    from adapt_vision.storage.atomic import json_bytes, write_bytes_atomic

    frozen = freeze_from_pilot(build_catalog(), pd.read_csv(pilot_csv),
                               now=datetime.now(UTC), pilot_ref=pilot_ref,
                               families=tuple(family) if family else None)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_bytes_atomic(out, json_bytes(frozen.model_dump(mode="json")))
    typer.echo(f"{out} {catalog_sha256(frozen)}")


@app.command("policy-run")
def policy_run_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    category: Annotated[str, typer.Option(help="Kategori")],
    target: Annotated[str, typer.Option(help="clean | lighting | blur | resolution")],
    policy: Annotated[str, typer.Option(help="e0 | e1 | e2 | b0 | b1 | b2 | b3 | b4 | b5 | b6")],
    cache_dir: Annotated[Path, typer.Option(help="Ortak deney önbelleği (DEC-003 §4)")],
    out: Annotated[Path, typer.Option(help="Politika koşusu çıktı dizini")],
    catalog: Annotated[Path, typer.Option(help="Dondurulmuş katalog")] = Path(
        "configs/action_catalog_v2.json"),
    family: Annotated[str, typer.Option(help="Model ailesi")] = "patchcore",
    seed: Annotated[int, typer.Option(help="Politika/model tohumu")] = 0,
    budget: Annotated[list[str] | None, typer.Option(help="anahtar=değer, tekrarlanır")] = None,
    max_fits: Annotated[int, typer.Option(help="Pahalı fit sınırı")] = 8,
    isolate: Annotated[bool, typer.Option(help="Ayrı süreç + zaman aşımı (Colab)")] = False,
    llm: Annotated[str, typer.Option(help="B3–B5 ajanları: rule | local | replay")] = "rule",
    replay_dir: Annotated[Path | None, typer.Option(help="LLM yanıt kaydı dizini")] = None,
    evidence_db: Annotated[Path | None, typer.Option(help="Kanıt koleksiyonu")] = None,
    config_dir: Annotated[Path, typer.Option(help="configs/ kökü")] = Path("configs"),
) -> None:
    """Tek politika koşusu: politika × kategori × hedef × seed (DEC-004, DEC-005)."""
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.data.corruptions import dev_conditions
    from adapt_vision.domain.actions import ActionCatalog
    from adapt_vision.domain.policy import PolicyRunSpec
    from adapt_vision.execution.catalog import catalog_sha256
    from adapt_vision.execution.evaluator import CachedEvaluator
    from adapt_vision.execution.quality_signal import quality_signal
    from adapt_vision.policies.registry import AGENT_POLICIES, build_policy
    from adapt_vision.policies.runner import run_policy

    if llm not in ("rule", "local", "replay"):
        raise typer.BadParameter(f"bilinmeyen LLM kipi: {llm}")
    if llm != "rule" and replay_dir is None:
        raise typer.BadParameter("--replay-dir gerekli (yanıtlar yeniden üretim için saklanır)")
    contents = open_bundle(bundle_dir)
    frozen = ActionCatalog.model_validate_json(catalog.read_text(encoding="utf-8"))
    try:
        limits = parse_budget(budget or list(DEFAULT_BUDGET))
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    spec = PolicyRunSpec(policy_id=policy, family=family, category=category, target=target,
                         seed=seed, catalog_sha256=catalog_sha256(frozen), budget=limits,
                         max_fits=max_fits)
    evaluator = CachedEvaluator(contents, category=category, seed=seed, cache_root=cache_dir,
                                conditions=dev_conditions(), isolate=isolate)
    advisor = None
    if policy in AGENT_POLICIES:
        advisor = build_advisor(policy, contents=contents, category=category, target=target,
                                seed=seed, family=family, cache_dir=cache_dir, catalog=frozen,
                                out_root=out / "cases", llm=llm, replay_dir=replay_dir,
                                evidence_db=evidence_db, config_dir=config_dir)
    result = run_policy(spec, build_policy(policy, advisor=advisor), catalog=frozen,
                        evaluate=evaluator,
                        out_dir=out, analyze=lambda: quality_signal(
                            contents, category=category, target=spec.target))
    typer.echo(json.dumps({
        "run_id": result.run_id, "stop_reason": result.stop_reason, "n_fits": result.n_fits,
        "initial_q": result.initial_q, "incumbent_q": result.incumbent_q,
        "incumbent_actions": list(result.incumbent_action_ids), "spent": result.spent},
        indent=2, ensure_ascii=False))


def build_advisor(policy: str, *, contents: Any, category: str, target: str, seed: int,
                  family: str, cache_dir: Path, catalog: Any, out_root: Path, llm: str,
                  replay_dir: Path | None, evidence_db: Path | None, config_dir: Path) -> Any:
    """B3–B5 için ajan danışmanı: araçlar, TAG grafı ve (isteğe bağlı) yerel LLM geçidi."""
    from adapt_vision.agents.advisor import case_advisor
    from adapt_vision.agents.gateway import LLMGateway
    from adapt_vision.agents.llm import ReplayClient
    from adapt_vision.agents.local_llm import LocalHFClient
    from adapt_vision.agents.models import ModelRouter
    from adapt_vision.agents.prompts import PromptRegistry
    from adapt_vision.agents.research_tools import (
        PERMISSIONS,
        ResearchContext,
        build_research_tools,
    )
    from adapt_vision.agents.routing import TagGraph
    from adapt_vision.agents.tools import ToolGateway
    from adapt_vision.evidence.store import EvidenceStore
    from adapt_vision.policies.registry import ADVISOR_MODE

    evidence = EvidenceStore(evidence_db) if evidence_db else None
    tools = ToolGateway(build_research_tools(ResearchContext(contents, cache_dir, catalog,
                                                             evidence)), PERMISSIONS)
    gateway = None
    if llm != "rule":
        router = ModelRouter.load(config_dir / "agents" / "models_local.json")
        name = router.route("reasoning").models[0]
        inner = (LocalHFClient(model_name=name, revision=router.config.revisions.get(name))
                 if llm == "local" else None)
        gateway = LLMGateway(ReplayClient(replay_dir, inner), router,
                             PromptRegistry(config_dir / "prompts"))
    return case_advisor(ADVISOR_MODE[policy], category=category, target=target, seed=seed,
                        family=family, tools=tools,
                        graph=TagGraph.load(config_dir / "agents" / "tag_graph_v1.json"),
                        out_root=out_root, gateway=gateway)


@app.command("agent-case")
def agent_case_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    category: Annotated[str, typer.Option(help="Kategori")],
    target: Annotated[str, typer.Option(help="clean | lighting | blur | resolution")],
    cache_dir: Annotated[Path, typer.Option(help="Ortak deney önbelleği")],
    out: Annotated[Path, typer.Option(help="Vaka çıktı dizini")],
    catalog: Annotated[Path, typer.Option(help="Dondurulmuş katalog")] = Path(
        "configs/action_catalog_v2.json"),
    config_dir: Annotated[Path, typer.Option(help="configs/ kökü")] = Path("configs"),
    family: Annotated[str, typer.Option(help="Model ailesi")] = "patchcore",
    seed: Annotated[int, typer.Option(help="Tohum")] = 0,
    config_key: Annotated[str | None, typer.Option(help="Incumbent (varsayılan E0)")] = None,
    llm: Annotated[str, typer.Option(help="rule | local | replay | anthropic")] = "rule",
    models_file: Annotated[Path | None, typer.Option(
        help="Model zinciri (varsayılan: local → models_local.json, diğer → models.json)")] = None,
    replay_dir: Annotated[Path | None, typer.Option(help="LLM yanıt kaydı dizini")] = None,
    static: Annotated[bool, typer.Option(help="Ablation: dinamik routing yok")] = False,
    evidence_db: Annotated[Path | None, typer.Option(help="Kanıt koleksiyonu")] = None,
    no_judge: Annotated[bool, typer.Option(help="Ablation: kanıt doğrulayıcı yok")] = False,
    keys_dir: Annotated[Path | None, typer.Option(help="Ajan anahtarları (repo dışı)")] = None,
) -> None:
    """Bir ajan teşhis döngüsü: sinyaller, koşullu roller, karar izi (needs §10.1)."""
    from adapt_vision.agents.gateway import LLMGateway
    from adapt_vision.agents.judge import Judge
    from adapt_vision.agents.llm import AnthropicClient, ReplayClient
    from adapt_vision.agents.local_llm import LocalHFClient
    from adapt_vision.agents.models import ModelRouter
    from adapt_vision.agents.prompts import PromptRegistry
    from adapt_vision.agents.research_tools import (
        PERMISSIONS,
        ResearchContext,
        build_research_tools,
    )
    from adapt_vision.agents.roles import CaseSpec, default_roles
    from adapt_vision.agents.routing import TagGraph
    from adapt_vision.agents.security import KeyStore
    from adapt_vision.agents.supervisor import SecurityContext, run_case
    from adapt_vision.agents.tools import ToolGateway
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.domain.actions import ActionCatalog
    from adapt_vision.evidence.store import EvidenceStore
    from adapt_vision.execution.catalog import initial_config
    from adapt_vision.storage.events import EventLog

    if llm not in ("rule", "local", "replay", "anthropic"):
        raise typer.BadParameter(f"bilinmeyen LLM kipi: {llm}")
    if llm != "rule" and replay_dir is None:
        raise typer.BadParameter("--replay-dir gerekli (yanıtlar yeniden üretim için saklanır)")
    out.mkdir(parents=True, exist_ok=True)
    (out / "trace.jsonl").unlink(missing_ok=True)
    log = EventLog(out / "trace.jsonl")
    frozen = ActionCatalog.model_validate_json(catalog.read_text(encoding="utf-8"))
    evidence = EvidenceStore(evidence_db) if evidence_db else None
    tools = ToolGateway(build_research_tools(ResearchContext(open_bundle(bundle_dir), cache_dir,
                                                             frozen, evidence)),
                        PERMISSIONS, log=log)
    gateway, local = None, None
    if llm != "rule":
        default = "models_local.json" if llm == "local" else "models.json"
        router = ModelRouter.load(models_file or config_dir / "agents" / default)
        inner = None
        if llm == "anthropic":
            inner = AnthropicClient(server_side_fallback=router.config.server_side_fallback)
        elif llm == "local":
            name = router.route("reasoning").models[0]
            inner = local = LocalHFClient(model_name=name,
                                          revision=router.config.revisions.get(name))
        gateway = LLMGateway(ReplayClient(replay_dir, inner), router,
                             PromptRegistry(config_dir / "prompts"), log=log)
    spec = CaseSpec(category=category, target=target, seed=seed, family=family,
                    config_key=config_key or initial_config(family).key())
    result = run_case(spec, roles=default_roles(), tools=tools,
                      graph=TagGraph.load(config_dir / "agents" / "tag_graph_v1.json"),
                      out_dir=out, log=log, gateway=gateway, static=static,
                      judge=None if no_judge else Judge(),
                      security=SecurityContext(KeyStore(keys_dir)) if keys_dir else None)
    typer.echo(json.dumps({"case_id": result.case_id, "signals": list(result.signals),
                           "active": list(result.activation.active),
                           "skipped": result.activation.skipped,
                           "plan": result.state.get("plan", []),
                           "status": result.state.get("status"),
                           "llm_revision": local.revision if local else None,
                           "llm_precision": local.precision if local else None},
                          indent=2, ensure_ascii=False))


@app.command("mcp-serve")
def mcp_serve_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    cache_dir: Annotated[Path, typer.Option(help="Ortak deney önbelleği")],
    catalog: Annotated[Path, typer.Option(help="Dondurulmuş katalog")] = Path(
        "configs/action_catalog_v2.json"),
) -> None:
    """MCP sunucusu (stdio): salt okur araştırma araçları (ADR-011 §1)."""
    from adapt_vision.agents.research_tools import (
        PERMISSIONS,
        ResearchContext,
        build_research_tools,
    )
    from adapt_vision.agents.tools import ToolGateway
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.domain.actions import ActionCatalog
    from adapt_vision.interfaces.mcp_server import build_mcp_server

    frozen = ActionCatalog.model_validate_json(catalog.read_text(encoding="utf-8"))
    gateway = ToolGateway(build_research_tools(ResearchContext(open_bundle(bundle_dir),
                                                               cache_dir, frozen)), PERMISSIONS)
    build_mcp_server(gateway).run("stdio")


# DEC-006: bütün politikalara aynı bütçe vektörü (duvar saati + LLM token; yerel CPU).
DEFAULT_BUDGET = ("wall_seconds=6173.1", "llm_input_tokens=60000", "llm_output_tokens=60000")
DEFAULT_EVIDENCE_DOCS = ("docs/protocol.md", "docs/data_card.md")


@app.command("evidence-index")
def evidence_index_cmd(
    db: Annotated[Path, typer.Option(help="Kanıt koleksiyonu (SQLite)")],
    doc: Annotated[list[Path] | None, typer.Option(help="Belge (tekrarlanabilir)")] = None,
    forbid: Annotated[list[Path] | None, typer.Option(help="Alınmayacak kök (final)")] = None,
) -> None:
    """Onaylı belgelerden kanıt koleksiyonu kurar (needs §10; ADR-011 §4)."""
    from adapt_vision.evidence.store import EvidenceStore

    docs = doc or [Path(d) for d in DEFAULT_EVIDENCE_DOCS] + sorted(
        Path("docs/decisions").glob("*.md"))
    store = EvidenceStore(db)
    added = sum(store.ingest(d, source=d.as_posix(), forbidden=forbid or ()) for d in docs)
    typer.echo(json.dumps({"added": added, "passages": len(store.passages())}))
