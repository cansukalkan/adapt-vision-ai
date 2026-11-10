"""Final değerlendiriciye yalnız evaluation paketi erişebilir (spec §2, AC-14)."""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "adapt_vision"
FORBIDDEN = "adapt_vision.evaluation.final"


def imported_modules(source: str, package: list[str]) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package[: len(package) - (node.level - 1)]
                module = ".".join(base + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            names.add(module)
            names.update(f"{module}.{alias.name}" for alias in node.names)
    return names


def _package_of(py: Path) -> list[str]:
    rel = py.relative_to(SRC)
    return ["adapt_vision", *rel.parts[:-1]]


def _is_forbidden(name: str) -> bool:
    return name == FORBIDDEN or name.startswith(FORBIDDEN + ".")


def test_only_evaluation_package_imports_final_evaluator():
    offenders = []
    for py in SRC.rglob("*.py"):
        if py.relative_to(SRC).parts[0] == "evaluation":
            continue
        names = imported_modules(py.read_text(encoding="utf-8"), _package_of(py))
        offenders += [f"{py.relative_to(SRC)} -> {n}" for n in names if _is_forbidden(n)]
    assert offenders == []


def test_scanner_detects_absolute_and_relative_forms():
    pkg = ["adapt_vision", "agents"]
    assert any(map(_is_forbidden, imported_modules(
        "from adapt_vision.evaluation.final import run", pkg)))
    assert any(map(_is_forbidden, imported_modules("from adapt_vision.evaluation import final", pkg)))
    assert any(map(_is_forbidden, imported_modules("from ..evaluation import final", pkg)))
    assert any(map(_is_forbidden, imported_modules("import adapt_vision.evaluation.final", pkg)))
    assert not any(map(_is_forbidden, imported_modules("from ..evaluation import metrics", pkg)))
