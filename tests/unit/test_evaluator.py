import time

import pytest

from adapt_vision.execution.catalog import ExperimentConfig
from adapt_vision.execution.evaluator import CachedEvaluator, timeout_seconds, upper_cost
from tests.fixtures.experiments import (
    CATALOG,
    failing_experiment,
    fast_experiment,
    slow_experiment,
)

CFG = ExperimentConfig(family="classic", model={"image_size": 32})


def _evaluator(tmp_path, fn, *, seed=0, **kw):
    return CachedEvaluator(None, category="capsule", seed=seed, cache_root=tmp_path,
                           experiment_fn=fn, **kw)


def test_cache_key_is_config_category_seed_and_hit_returns_original_cost(tmp_path):
    """DEC-003 §4 / needs §11.4: önbellek ortak; isabette orijinal (sanal) maliyet döner."""
    ev = _evaluator(tmp_path, fast_experiment)
    first = ev(CFG)
    assert not first.cache_hit and first.ok and first.cost["wall_seconds"] == 1.0
    again = _evaluator(tmp_path, failing_experiment)(CFG)
    assert again.cache_hit and again.cost == first.cost
    assert ev.path_for(CFG) == tmp_path / "capsule" / "seed0" / CFG.key()[:16]
    assert not _evaluator(tmp_path, fast_experiment, seed=1)(CFG).cache_hit


def test_failed_run_is_cached_and_charged(tmp_path):
    """DEC-004 §3: başarısız deney maliyete yazılır ve yeniden oynatmada tekrar koşmaz."""
    first = _evaluator(tmp_path, failing_experiment)(CFG)
    assert not first.ok and first.cost["wall_seconds"] == 2.0
    assert _evaluator(tmp_path, fast_experiment)(CFG).cache_hit


def test_upper_cost_sums_actions_and_timeout_uses_gpu_or_wall():
    """DEC-004 §3: başlangıçtan farkı oluşturan eylemlerin üst maliyetleri toplanır."""
    one = upper_cost(("d_illum_gain",), CATALOG)
    two = upper_cost(("d_illum_gain", "m_pc_coreset_005"), CATALOG)
    extra = CATALOG.get("m_pc_coreset_005").upper_cost["gpu_seconds"]
    assert two["gpu_seconds"] == pytest.approx(one["gpu_seconds"] + extra)
    with pytest.raises(ValueError):
        upper_cost((), CATALOG)
    assert timeout_seconds({"gpu_seconds": 0.0, "wall_seconds": 5.0}) == 5.0
    assert timeout_seconds({"cpu_seconds": 3.0}) is None


def test_isolated_run_times_out_and_records_tool_timeout(tmp_path):
    """DEC-004 §3: rezervi aşan deney durdurulur; harcanan süre maliyettir."""
    ev = _evaluator(tmp_path, slow_experiment, isolate=True)
    t0 = time.perf_counter()
    res = ev(CFG, timeout=1.0)
    assert time.perf_counter() - t0 < 25
    assert not res.ok and res.metrics["error"].startswith("TOOL_TIMEOUT")
    assert res.cost["wall_seconds"] >= 1.0
    assert ev(CFG, timeout=1.0).cache_hit


def test_isolated_run_returns_child_metrics(tmp_path):
    res = _evaluator(tmp_path, fast_experiment, isolate=True)(CFG, timeout=60.0)
    assert res.ok and not res.cache_hit
