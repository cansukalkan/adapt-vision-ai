"""Run ortamı kaydı (NFR-01, NFR-07). Ortam değişkeni DEĞERLERİ kaydedilmez (NFR-09)."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

KEY_PACKAGES = (
    "adapt-vision", "numpy", "pandas", "pillow", "pyarrow", "pydantic", "typer",
    "torch", "torchvision", "anomalib", "mlflow", "optuna",
)


def _package_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for name in KEY_PACKAGES:
        try:
            versions[name] = version(name)
        except PackageNotFoundError:
            versions[name] = None
    return versions


def _git(repo_dir: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args], cwd=repo_dir, capture_output=True, text=True, timeout=10, check=False
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def _git_info(repo_dir: Path) -> dict[str, Any]:
    commit = _git(repo_dir, "rev-parse", "HEAD")
    if commit is None:
        return {"commit": None, "dirty": None}
    status = _git(repo_dir, "status", "--porcelain")
    return {"commit": commit, "dirty": None if status is None else bool(status)}


def _torch_info() -> dict[str, Any]:
    try:
        import torch
    except ImportError:
        return {"available": False}
    cuda = torch.cuda.is_available()
    devices = []
    if cuda:
        for i in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(i)
            devices.append({"name": props.name, "total_memory_bytes": props.total_memory})
    return {
        "available": True,
        "version": torch.__version__,
        "cuda_available": cuda,
        "cuda_version": torch.version.cuda,
        "cudnn_version": torch.backends.cudnn.version() if cuda else None,
        "devices": devices,
    }


def capture_environment(repo_dir: Path | None = None) -> dict[str, Any]:
    repo_dir = repo_dir or Path.cwd()
    return {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "python": sys.version,
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "packages": _package_versions(),
        "git": _git_info(repo_dir),
        "torch": _torch_info(),
    }
