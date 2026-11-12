from adapt_vision.agents.roles import CaseSpec, default_roles
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.supervisor import run_case
from adapt_vision.domain.policy import PolicyRunSpec
from adapt_vision.domain.resources import ResourceUsage
from adapt_vision.execution.catalog import catalog_sha256
from adapt_vision.execution.evaluator import Evaluation
from adapt_vision.interfaces.trace_view import (
    find_cases,
    find_policy_runs,
    load_case,
    policy_steps,
)
from adapt_vision.policies.fixed import NoAdaptation
from adapt_vision.policies.runner import run_policy
from adapt_vision.storage.events import EventLog
from tests.fixtures.agents import fake_tools
from tests.fixtures.experiments import CATALOG, ROOT


def make_case(out):
    log = EventLog(out / "trace.jsonl")
    spec = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)
    graph = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
    return run_case(spec, roles=default_roles(), tools=fake_tools(fn=1, log=log), graph=graph,
                    out_dir=out, log=log)


def make_policy_run(out):
    def evaluate(config, timeout=None):
        return Evaluation({"status": "ok", "config_key": config.key(),
                           "results": {"clean": {"image_auroc": 0.9}},
                           "resources": ResourceUsage(device="cpu").model_dump(mode="json")},
                          cache_hit=False)

    spec = PolicyRunSpec(policy_id="e0", family="patchcore", category="capsule", target="clean",
                         seed=0, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"gpu_seconds": 7200.0})
    return run_policy(spec, NoAdaptation(), catalog=CATALOG, evaluate=evaluate, out_dir=out)


def test_loaders_read_cases_and_policy_runs(tmp_path):
    """needs §18 / FR-11: karar izi ve deney konsolu yalnız kayıtlı çıktıları okur."""
    res = make_case(tmp_path / "cases" / "c1")
    make_policy_run(tmp_path / "policies" / "e0")
    assert find_cases(tmp_path) == [tmp_path / "cases" / "c1"]
    view = load_case(tmp_path / "cases" / "c1")
    assert view.case["case_id"] == res.case_id and len(view.decisions) == len(res.decisions)
    assert {"role", "agent_id", "activated", "reason"} <= set(view.decisions.columns)
    assert {"a2a.message", "tool.call"} <= set(view.events.event_type)
    assert view.state["status"] == "planned"
    runs = find_policy_runs(tmp_path)
    assert list(runs.policy) == ["e0"] and runs.stop_reason.iloc[0] == "policy_stop"
    assert policy_steps(runs.path.iloc[0]).empty
