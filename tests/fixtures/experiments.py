"""Dondurulmuş katalog ve sahte deney fonksiyonları (politika ve evaluator testleri).

Fonksiyonlar modül düzeyindedir; spawn ile açılan alt süreç bunları içe aktarabilir.
"""

import time
from pathlib import Path

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.resources import ResourceUsage
from adapt_vision.storage.atomic import json_bytes

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ActionCatalog.model_validate_json(
    (ROOT / "configs" / "action_catalog_v1.json").read_text(encoding="utf-8"))


def fake_metrics(config, *, status="ok", wall=1.0, results=None):
    return {"status": status, "config_key": config.key(),
            "results": results or {"clean": {"image_auroc": 0.9, "aupro": 0.8}},
            "resources": ResourceUsage(device="cpu", cpu_seconds=wall, wall_seconds=wall,
                                       failed=status != "ok").model_dump(mode="json")}


def _write(out_dir: Path, metrics):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_bytes(json_bytes(metrics))
    return metrics


def fast_experiment(contents, *, config, out_dir, **kwargs):
    return _write(out_dir, fake_metrics(config))


def failing_experiment(contents, *, config, out_dir, **kwargs):
    _write(out_dir, fake_metrics(config, status="failed", wall=2.0))
    raise RuntimeError("model çöktü")


def slow_experiment(contents, *, config, out_dir, **kwargs):
    time.sleep(30)
    return fast_experiment(contents, config=config, out_dir=out_dir)
