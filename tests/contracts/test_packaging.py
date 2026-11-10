"""Paketleme sözleşmesi: yerelde çalışan her modül depoda ve dağıtılan pakette de olmalı.

Sprint 2'de `.gitignore`'daki `data/` kuralı `src/adapt_vision/data/` paketini sessizce
dışlamıştı; yerel testler geçerken Colab kurulumu modülü bulamadı. Bu testler o hata
sınıfını yakalar (NFR-11).
"""

import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"


def _source_files() -> set[str]:
    return {p.relative_to(ROOT).as_posix() for p in SRC.rglob("*.py")
            if "__pycache__" not in p.parts}


def test_every_source_file_is_tracked_by_git():
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        pytest.skip("git deposu yok")
    tracked = subprocess.run(["git", "ls-files", "src"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout.split()
    untracked_or_ignored = sorted(_source_files() - set(tracked))
    staged = subprocess.run(["git", "diff", "--cached", "--name-only", "--", "src"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.split()
    missing = [f for f in untracked_or_ignored if f not in staged]
    ignored = subprocess.run(["git", "check-ignore", *missing], cwd=ROOT, capture_output=True,
                             text=True).stdout.split() if missing else []
    assert not ignored, f".gitignore kaynak dosyalarını dışlıyor: {ignored}"


def test_built_wheel_contains_every_module(tmp_path):
    if shutil.which("uv") is None:
        pytest.skip("uv yok")
    subprocess.run(["uv", "build", "--wheel", "-q", "-o", str(tmp_path)], cwd=ROOT, check=True)
    (wheel,) = tmp_path.glob("*.whl")
    in_wheel = {n for n in zipfile.ZipFile(wheel).namelist() if n.endswith(".py")}
    expected = {f.removeprefix("src/") for f in _source_files()}
    assert sorted(expected - in_wheel) == []
