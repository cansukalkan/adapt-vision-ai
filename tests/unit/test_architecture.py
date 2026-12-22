"""Mimari bağımlılık kuralları (katmanlar arası import sınırları).

Kaynak kod ``ast`` ile taranır; yasak bir import eklenirse test düşer. Kurallar bugünkü
mimariyi korur (docs/architecture_components.md):

- ``domain`` saf iş kavramlarıdır: veri tabanı, model, ajan veya arayüz katmanına bağlanmaz.
- ``vision`` (model) ve ``storage`` (veri tabanı) birbirinden ve ajanlardan bağımsızdır.
- ``agents`` HTTP/CLI arayüzünü ve worker sürecini tanımaz.
- ``interfaces`` (API/CLI) en üst katmandır: hiçbir alt katman onu import etmez.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "adapt_vision"

FORBIDDEN: dict[str, set[str]] = {
    "domain": {"storage", "vision", "agents", "execution", "interfaces", "experiments",
               "evaluation"},
    "vision": {"storage", "agents", "execution", "interfaces"},
    "storage": {"vision", "agents", "execution", "interfaces"},
    "agents": {"execution", "interfaces"},
    "experiments": {"execution", "interfaces"},
    "evaluation": {"execution", "interfaces"},
    "evidence": {"execution", "interfaces"},
    "data": {"execution", "interfaces"},
    "office": {"storage", "vision", "agents", "execution", "interfaces"},
}

# Bilinçli, gerekçeli istisnalar. Yeni bir istisna ancak buraya gerekçesiyle yazılarak eklenir.
ALLOWED: dict[tuple[str, str], str] = {
    ("domain/contracts.py", "agents"): "JSON Schema dışa aktarıcısı Hakem raporu (JudgeReport) "
                                       "şemasını da yazar; çalışma anında değil, yalnız "
                                       "'adapt contracts export' komutunda yüklenir.",
}


def _imports(path: Path) -> set[str]:
    """Dosyanın import ettiği adapt_vision alt paketleri (fonksiyon içi importlar dahil)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        names: list[str] = []
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names = [node.module]
        elif isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        for name in names:
            parts = name.split(".")
            if parts[0] == "adapt_vision" and len(parts) > 1:
                found.add(parts[1])
    return found


def _violations(layer: str) -> list[str]:
    bad = []
    for path in sorted((SRC / layer).rglob("*.py")):
        relative = path.relative_to(SRC).as_posix()
        for target in sorted(_imports(path) & FORBIDDEN[layer]):
            if (relative, target) in ALLOWED:
                continue
            bad.append(f"{relative} → adapt_vision.{target}")
    return bad


@pytest.mark.parametrize("layer", sorted(FORBIDDEN))
def test_layer_does_not_import_forbidden_layers(layer):
    assert (SRC / layer).is_dir(), f"katman yok: {layer}"
    assert _violations(layer) == []


def test_the_checker_catches_a_forbidden_import(tmp_path):
    """Kural denetleyicisinin kendisi çalışıyor mu (yanlış güven vermesin)."""
    sample = tmp_path / "x.py"
    sample.write_text("def f():\n    from adapt_vision.interfaces.api import create_app\n",
                      encoding="utf-8")
    assert _imports(sample) == {"interfaces"}
