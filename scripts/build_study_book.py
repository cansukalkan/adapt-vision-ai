# ruff: noqa: E501  (CSS kalıbı ve düzenli ifadeler uzun satırlardır)
"""Çalışma kitabını (docs/calisma_kitabi.md) ya da başka bir docs belgesini PDF'e çevirir.

Kullanım:  uv run --with markdown python scripts/build_study_book.py [kaynak.md ...]
Çıktı:     her kaynak için yanına aynı adlı .pdf (ara HTML: build/<ad>.html).
           Kaynak verilmezse docs/calisma_kitabi.md.

Markdown → HTML (python-markdown) → Microsoft Edge ekransız "PDF olarak yazdır".
Her "Bölüm" ve "Ek" yeni sayfada başlar; görseller docs/ klasörüne göre çözülür.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT / "docs" / "calisma_kitabi.md"
URL = re.compile(r"(?<![\"'=])(https?://[^\s<]*[^\s<.,;:)])")
EDGE = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")]

LIST = re.compile(r"^(\s*)([-*]|\d+\.)\s")

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.5; color: #1f2933; }
h1 { font-size: 20pt; color: #b91c1c; border-bottom: 2px solid #b91c1c; padding-bottom: 4px; margin-top: 0; }
h1.newpage { page-break-before: always; }
h2 { font-size: 13.5pt; color: #1e3a8a; margin-top: 18px; border-bottom: 1px solid #cbd5e1; padding-bottom: 2px; }
h3 { font-size: 11.5pt; color: #334155; margin-top: 14px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9.5pt; page-break-inside: avoid; }
th, td { border: 1px solid #cbd5e1; padding: 4px 6px; vertical-align: top; }
th { background: #eef2ff; text-align: left; }
tr:nth-child(even) td { background: #f8fafc; }
code { font-family: Consolas, monospace; font-size: 9pt; background: #f1f5f9; padding: 1px 3px; border-radius: 3px; }
pre { background: #f1f5f9; border-left: 3px solid #1e3a8a; padding: 8px 10px; page-break-inside: avoid; white-space: pre-wrap; }
pre code { background: none; padding: 0; }
blockquote { border-left: 4px solid #b91c1c; background: #fef2f2; margin: 8px 0; padding: 6px 12px; }
p:has(> img) { text-align: center; page-break-inside: avoid; }
img { max-width: 100%; max-height: 225mm; border: 1px solid #cbd5e1; border-radius: 4px; }
hr { border: none; }
a { color: #1e3a8a; text-decoration: none; word-break: break-all; }
li { margin: 2px 0; }
"""


def normalize(md: str) -> str:
    """python-markdown'ın sıkı kurallarına uyum: 4'lük girinti, listeden önce boş satır."""
    out: list[str] = []
    fence = False
    for line in md.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
            out.append(line.lstrip())
            continue
        if fence:
            out.append(line[min(len(line) - len(line.lstrip()), 3):] if line.startswith("   ") else line)
            continue
        n = len(line) - len(line.lstrip(" "))
        if n and line.strip():
            line = " " * (4 * ((n + 3) // 4)) + line.lstrip(" ")
        prev = out[-1] if out else ""
        if LIST.match(line) and prev.strip() and not LIST.match(prev) and not prev.startswith(" "):
            out.append("")
        out.append(line)
    return "\n".join(out)


def build_html(src: Path, html: Path) -> None:
    text = src.read_text(encoding="utf-8")
    text = re.sub(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)", r"\1", text)  # bağlantılar düz metin; görseller kalır
    body = markdown.markdown(normalize(text), extensions=["tables", "fenced_code", "sane_lists"])
    body = re.sub(r"<h1>(Bölüm|Ek)", r'<h1 class="newpage">\1', body)
    body = URL.sub(r'<a href="\1">\1</a>', body)  # açık yazılmış adresler PDF'te tıklanabilir
    title = re.search(r"^# (.+)$", text, re.M)
    base = src.parent.as_uri() + "/"
    html.parent.mkdir(parents=True, exist_ok=True)
    html.write_text(
        "<!DOCTYPE html><html lang='tr'><head><meta charset='utf-8'>"
        f"<base href='{base}'><title>{title.group(1) if title else src.stem}</title>"
        f"<style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")


def print_pdf(html: Path, pdf: Path) -> None:
    edge = next((p for p in EDGE if p.exists()), None)
    if edge is None:
        sys.exit("Microsoft Edge bulunamadı; HTML hazır: " + str(html))
    profile = ROOT / "build" / "edge-pdf-profile"
    subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={profile}", "--allow-file-access-from-files",
                    f"--print-to-pdf={pdf}", html.as_uri()], check=False, timeout=180,
                   capture_output=True)
    if not pdf.exists():
        sys.exit("PDF üretilemedi; HTML hazır: " + str(html))


def build(src: Path) -> None:
    html = ROOT / "build" / f"{src.stem}.html"
    pdf = src.with_suffix(".pdf")
    before = pdf.stat().st_mtime if pdf.exists() else 0
    build_html(src, html)
    print_pdf(html, pdf)
    if pdf.stat().st_mtime <= before:
        sys.exit(f"PDF güncellenmedi: {pdf}")
    print(f"Kaydedildi: {pdf}")


if __name__ == "__main__":
    for arg in sys.argv[1:] or [str(DEFAULT_SRC)]:
        build(Path(arg).resolve())
