from adapt_vision.agents.research_tools import PERMISSIONS, ResearchContext, build_research_tools
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.agents import ToolCall
from adapt_vision.execution.catalog import catalog_sha256, initial_config
from adapt_vision.execution.evaluator import CachedEvaluator
from tests.fixtures.experiments import CATALOG


def test_research_tools_read_cache_and_dev_search_only(contents, tmp_path):
    """needs §17: araçlar önbellekten okur, fit başlatmaz; sonuç yoksa INSUFFICIENT_EVIDENCE."""
    cfg, conds = initial_config("classic"), dev_conditions()[:2]
    CachedEvaluator(contents, category="bottle", seed=0, cache_root=tmp_path, conditions=conds,
                    n_bootstrap=50)(cfg)
    gw = ToolGateway(build_research_tools(ResearchContext(contents, tmp_path, CATALOG)),
                     PERMISSIONS)

    def call(tool, args, role="supervisor"):
        return gw.call(ToolCall(call_id=f"c_{tool}", tool=tool, arguments=args,
                                caller=f"{role}.v1"), caller_role=role, trace_id="t1")

    summary = call("experiment_summary", {"category": "bottle", "seed": 0,
                                          "config_key": cfg.key()})
    assert summary.ok and set(summary.data["conditions"]) == {"clean", *(c.name for c in conds)}
    assert all(v["false_negatives"] >= 0 for v in summary.data["conditions"].values())
    missing = call("experiment_summary", {"category": "bottle", "seed": 1,
                                          "config_key": cfg.key()})
    assert not missing.ok and missing.error["code"] == "INSUFFICIENT_EVIDENCE"
    quality = call("quality_signal", {"category": "bottle", "target": "lighting"})
    assert quality.ok and quality.data["status"] == "insufficient_samples"
    catalog = call("action_catalog", {"family": "classic"}, role="planner")
    assert catalog.ok and catalog.data["sha256"] == catalog_sha256(CATALOG)
    assert {a["id"] for a in catalog.data["actions"]} == {
        "d_illum_gain", "d_illum_flatfield", "d_aug_photometric", "d_resize_320"}
    denied = call("quality_signal", {"category": "bottle", "target": "lighting"}, role="planner")
    assert not denied.ok and denied.error["code"] == "PERMISSION_DENIED"
