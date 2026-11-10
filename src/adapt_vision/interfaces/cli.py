"""`adapt` komut satırı arayüzü (needs §17)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from adapt_vision.data.mvtec_scan import coverage_markdown, scan_mvtec
from adapt_vision.execution.environment import capture_environment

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
