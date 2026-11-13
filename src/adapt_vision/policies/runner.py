"""Politika koşusu döngüsü (needs §11.4; DEC-004 §3).

Döngü bütün politikalar için aynıdır. Bütçe, aday kuralı, kabul kapısı ve durma koşulları
politikadan bağımsız uygulanır; politika yalnız seçer. E0 değerlendirmesi ortaktır ve bütçeye
yazılmaz. Karar izi `trace.jsonl`'e, özet `result.json`'a yazılır. Kopmada aynı önbellekle yeniden
çağırmak yeterlidir: politikalar deterministiktir, tamamlanmış deneyler önbellekten gelir. İz
dosyası her koşuda yeniden yazılır. Analiz eylemi ucuzdur ve yeniden oynatmada tekrar ölçülür.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.errors import ArtifactMismatch
from adapt_vision.domain.policy import (
    PolicyRunResult,
    PolicyRunSpec,
    QualitySignal,
    StepRecord,
    StepStatus,
    StopReason,
)
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.execution.catalog import ExperimentConfig, catalog_sha256, initial_config
from adapt_vision.execution.evaluator import Evaluation, timeout_seconds, upper_cost
from adapt_vision.execution.resources import ResourceMeter
from adapt_vision.policies.base import PolicyState, Proposal, SelectionPolicy
from adapt_vision.policies.candidates import compose, neighbors, ordered
from adapt_vision.policies.objective import Outcome, accepts, outcome
from adapt_vision.storage.atomic import json_bytes, replace_bytes_atomic
from adapt_vision.storage.events import EventLog, make_event
from adapt_vision.storage.hashing import content_id, sha256_json

Evaluate = Callable[..., Evaluation]
Analyze = Callable[[], QualitySignal]
QUALITY_ACTION = "a_quality_profile"
MAX_UNAFFORDABLE = 10


def policy_run_id(spec: PolicyRunSpec) -> str:
    return content_id("prun", sha256_json(spec.model_dump(mode="json")))


def _status(ev: Evaluation, out: Outcome, state: PolicyState, base: Outcome,
            spec: PolicyRunSpec) -> StepStatus:
    if not ev.ok:
        return "failed"
    if not out.valid:
        return "invalid"
    if accepts(out, incumbent_q=state.incumbent_q, initial=base, tol=spec.tolerances):
        return "accepted"
    return "rejected"


def _analysis_step(state: PolicyState, ledger: BudgetLedger, proposal: Proposal,
                   analyze: Analyze | None) -> StepRecord | None:
    ids = proposal.action_ids or ()
    if ids != (QUALITY_ACTION,) or analyze is None:
        raise ValueError(f"desteklenmeyen analiz eylemi: {ids}")
    cost = state.catalog.get(QUALITY_ACTION).upper_cost
    if not ledger.fits(cost):
        return None
    reservation = ledger.reserve(cost)
    meter = ResourceMeter(device="cpu")
    with meter:
        signal = analyze()
    actual = meter.usage.budget_vector()
    ledger.settle(reservation, actual)
    state.quality = signal
    return StepRecord(step=state.step, kind="analysis", action_ids=ids, status="analysis",
                      cost=actual, rationale=proposal.rationale, incumbent_q=state.incumbent_q,
                      spent_after=dict(ledger.spent))


def _event(log: EventLog, run_id: str, record: StepRecord) -> None:
    log.append(make_event("policy.step", run_id, record.config_key or run_id, attributes={
        "step": record.step, "kind": record.kind, "status": record.status,
        "actions": ",".join(record.action_ids), "q_target": record.q_target,
        "incumbent_q": record.incumbent_q, "cache_hit": record.cache_hit,
        "gpu_seconds": record.cost.get("gpu_seconds", 0.0), "rationale": record.rationale}))


def run_policy(
    spec: PolicyRunSpec,
    policy: SelectionPolicy,
    *,
    catalog: ActionCatalog,
    evaluate: Evaluate,
    out_dir: Path,
    analyze: Analyze | None = None,
    clock: Callable[[], datetime] | None = None,
) -> PolicyRunResult:
    now = clock or (lambda: datetime.now(UTC))
    if policy.id != spec.policy_id:
        raise ValueError(f"politika {policy.id} ≠ spec {spec.policy_id}")
    if catalog.frozen_at is None or catalog_sha256(catalog) != spec.catalog_sha256:
        raise ArtifactMismatch("katalog dondurulmuş sürümle eşleşmiyor",
                               {"expected": spec.catalog_sha256})
    run_id, started = policy_run_id(spec), now()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "trace.jsonl").unlink(missing_ok=True)
    log = EventLog(out_dir / "trace.jsonl")

    initial: ExperimentConfig = initial_config(spec.family)
    base = outcome(evaluate(initial, timeout=None).metrics, spec.target)
    if not base.valid:
        raise ValueError("E0 değerlendirmesi geçersiz; politika koşusu başlatılamaz")
    state = PolicyState(spec=spec, catalog=catalog, initial=initial, incumbent_q=base.q,
                        evaluated={initial.key(): base.q})
    ledger = BudgetLedger(spec.budget)
    state.ledger = ledger
    n_fits = stale = unaffordable = 0
    stop: StopReason | None = None
    while stop is None:
        if n_fits >= spec.max_fits:
            stop = "max_fits"
            break
        if stale >= spec.tolerances.patience:
            stop = "patience"
            break
        if policy.neighbor_based:
            pool = neighbors(initial, state.incumbent_ids, catalog, state.evaluated)
            if not pool:
                stop = "no_feasible_action"
                break
            state.candidates = [c for c in pool
                                if ledger.fits(upper_cost(c.action_ids, catalog))]
            if not state.candidates:
                stop = "budget_exhausted"
                break
        proposal = policy.propose(state)
        if proposal.is_stop:
            stop = "policy_stop"
            break
        first = catalog.get(proposal.action_ids[0])
        if first.family is ActionFamily.ANALYSIS:
            record = _analysis_step(state, ledger, proposal, analyze)
            if record is None:
                stop = "budget_exhausted"
                break
        else:
            ids = ordered(proposal.action_ids, catalog)
            if policy.neighbor_based and ids not in {c.action_ids for c in state.candidates}:
                raise ValueError(f"{policy.id} aday dışı öneri: {ids}")
            config = compose(initial, ids, catalog)
            if config.key() in state.evaluated:
                raise ValueError(f"{policy.id} değerlendirilmiş yapılandırma önerdi: {ids}")
            cost = upper_cost(ids, catalog)
            if not ledger.fits(cost):
                policy.observe(state, proposal, None)
                unaffordable += 1
                if unaffordable >= MAX_UNAFFORDABLE:
                    stop = "budget_exhausted"
                continue
            unaffordable = 0
            reservation = ledger.reserve(cost)
            ev = evaluate(config, timeout=timeout_seconds(cost))
            ledger.settle(reservation, ev.cost)
            n_fits += 1
            out = outcome(ev.metrics, spec.target)
            state.evaluated[config.key()] = out.q
            status = _status(ev, out, state, base, spec)
            if status == "accepted":
                state.incumbent_ids, state.incumbent_q = ids, out.q
                stale = 0
            elif status == "rejected":
                stale += 1
            record = StepRecord(
                step=state.step, kind="fit", action_ids=ids, config_key=config.key(),
                status=status, q_target=out.q, clean_auroc=out.clean_auroc, aupro=out.aupro,
                cost=ev.cost, cache_hit=ev.cache_hit, rationale=proposal.rationale,
                incumbent_q=state.incumbent_q, spent_after=dict(ledger.spent))
        state.history.append(record)
        policy.observe(state, proposal, record)
        _event(log, run_id, record)

    result = PolicyRunResult(
        run_id=run_id, spec=spec, started_at=started, finished_at=now(),
        initial_config_key=initial.key(), initial_q=base.q,
        initial_clean_auroc=base.clean_auroc, initial_aupro=base.aupro,
        incumbent_action_ids=state.incumbent_ids,
        incumbent_config_key=compose(initial, state.incumbent_ids, catalog).key(),
        incumbent_q=state.incumbent_q, steps=tuple(state.history), spent=dict(ledger.spent),
        n_fits=n_fits, stop_reason=stop)
    log.append(make_event("policy.finished", run_id, run_id, attributes={
        "stop_reason": stop, "n_fits": n_fits, "incumbent_q": state.incumbent_q,
        "incumbent_actions": ",".join(state.incumbent_ids)}))
    replace_bytes_atomic(out_dir / "result.json", json_bytes(result.model_dump(mode="json")))
    return result
