"""``adapt`` komut satırı aracı.

Örnekler::

    uv run adapt data verify      # veri klasörü manifestle aynı mı?
    uv run adapt db upgrade       # veri tabanı şemasını güncelle
    uv run adapt db seed          # demo görüntülerini veri tabanına kaydet
    uv run adapt serve            # API + 3D ofis: http://127.0.0.1:8000
"""

from __future__ import annotations

import typer

from adapt_vision.config import get_settings
from adapt_vision.data import commands as data_commands

app = typer.Typer(help="ADAPT-Vision AI komutları", no_args_is_help=True)
data_app = typer.Typer(help="Veri seti işlemleri", no_args_is_help=True)
app.add_typer(data_app, name="data")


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


@data_app.command("split-draft")
def data_split_draft() -> None:
    """Grup bazlı split taslağını manifests/split_draft_v0.json'a yazar."""
    split = data_commands.make_split_draft(get_settings())
    for partition, counts in split["counts"].items():
        typer.echo(f"{partition:12} {sum(counts.values()):5d} görüntü")
