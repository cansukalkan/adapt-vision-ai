"""`adapt` komut satırı arayüzü (needs §17)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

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

    from adapt_vision.execution.catalog import build_catalog_v1, catalog_sha256
    from adapt_vision.execution.pilot import freeze_from_pilot
    from adapt_vision.storage.atomic import json_bytes, write_bytes_atomic

    frozen = freeze_from_pilot(build_catalog_v1(), pd.read_csv(pilot_csv),
                               now=datetime.now(UTC), pilot_ref=pilot_ref,
                               families=tuple(family) if family else None)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_bytes_atomic(out, json_bytes(frozen.model_dump(mode="json")))
    typer.echo(f"{out} {catalog_sha256(frozen)}")
