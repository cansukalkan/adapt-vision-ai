"""Ana deney kampanyası: DEC-005 matrisinin sıralı, kaldığı yerden süren yürütümü (PB-33).

- Her koşu politika × kategori × hedef × seed'dir;
  `out_root/<kategori>/seed<k>/<hedef>/<politika>/` altına yazılır.
- `result.json` aynı spec ile zaten varsa koşu atlanır ve kayıtlı sonuç kullanılır. Böylece
  kopmadan sonra "Run all" yalnız eksikleri koşar.
- Biten deneyler ortak önbellekten, ajan yanıtları replay kaydından gelir.
- Özet tablo her koşudan sonra atomik olarak yeniden yazılır; oturum koparsa kayıp olmaz.
"""

from __future__ import annotations

import csv
import io
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.policy import PolicyRunResult, PolicyRunSpec
from adapt_vision.policies.agentic import Advisor
from adapt_vision.policies.registry import AGENT_POLICIES, build_policy
from adapt_vision.policies.runner import Analyze, Evaluate, run_policy
from adapt_vision.storage.atomic import replace_bytes_atomic

TARGETS = ("clean", "lighting", "blur", "resolution")
COLUMNS = ("category", "seed", "target", "policy", "initial_q", "incumbent_q", "gain", "n_fits",
           "stop", "gpu_s", "llm_in", "llm_out", "actions", "reused")


@dataclass(frozen=True)
class Block:
    category: str
    seed: int
    policies: tuple[str, ...]
    targets: tuple[str, ...] = TARGETS


def blocks_from_manifest(runs: Iterable[dict[str, Any]],
                         order: Sequence[tuple[str, int]]) -> list[Block]:
    """Manifestteki koşu gruplarını verilen (kategori, seed) sırasına dizer."""
    table: dict[tuple[str, int], tuple[str, ...]] = {}
    for group in runs:
        for category in group["categories"]:
            for seed in group["seeds"]:
                table[(category, seed)] = tuple(group["policies"])
    if sorted(table) != sorted(order):
        raise ValueError(f"sıra manifestle örtüşmüyor: {sorted(set(table) ^ set(order))}")
    return [Block(c, s, table[(c, s)]) for c, s in order]


def _row(res: PolicyRunResult, reused: bool) -> dict[str, Any]:
    s = res.spec
    return {"category": s.category, "seed": s.seed, "target": s.target, "policy": s.policy_id,
            "initial_q": round(res.initial_q, 6), "incumbent_q": round(res.incumbent_q, 6),
            "gain": round(res.incumbent_q - res.initial_q, 6), "n_fits": res.n_fits,
            "stop": res.stop_reason, "gpu_s": round(res.spent.get("gpu_seconds", 0.0), 1),
            "llm_in": int(res.spent.get("llm_input_tokens", 0.0)),
            "llm_out": int(res.spent.get("llm_output_tokens", 0.0)),
            "actions": ",".join(res.incumbent_action_ids) or "-", "reused": reused}


def _write(path: Path, rows: list[dict[str, Any]]) -> None:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    replace_bytes_atomic(path, buf.getvalue().encode("utf-8"))


def run_campaign(
    blocks: Sequence[Block],
    *,
    catalog: ActionCatalog,
    catalog_sha256: str,
    budget: dict[str, float],
    out_root: Path,
    summary_path: Path,
    make_evaluator: Callable[[str, int], Evaluate],
    make_analyze: Callable[[str, str], Analyze],
    make_advisor: Callable[[str, str, str, int, Path], Advisor],
    max_fits: int = 8,
    family: str = "patchcore",
    log: Callable[[str], None] = print,
    clock: Callable[[], float] = time.monotonic,
) -> list[dict[str, Any]]:
    total = sum(len(b.policies) * len(b.targets) for b in blocks)
    rows: list[dict[str, Any]] = []
    started, done = clock(), 0
    for block in blocks:
        evaluate = make_evaluator(block.category, block.seed)
        for target in block.targets:
            for policy_id in block.policies:
                done += 1
                spec = PolicyRunSpec(policy_id=policy_id, family=family,
                                     category=block.category, target=target, seed=block.seed,
                                     catalog_sha256=catalog_sha256, budget=budget,
                                     max_fits=max_fits)
                out = out_root / block.category / f"seed{block.seed}" / target / policy_id
                saved = out / "result.json"
                reused = False
                if saved.exists():
                    res = PolicyRunResult.model_validate_json(saved.read_text(encoding="utf-8"))
                    reused = res.spec == spec
                if not reused:
                    advisor = (make_advisor(policy_id, block.category, target, block.seed,
                                            out / "cases")
                               if policy_id in AGENT_POLICIES else None)
                    res = run_policy(spec, build_policy(policy_id, advisor=advisor),
                                     catalog=catalog, evaluate=evaluate, out_dir=out,
                                     analyze=make_analyze(block.category, target))
                rows.append(_row(res, reused))
                _write(summary_path, rows)
                minutes = (clock() - started) / 60
                log(f"[{done}/{total}] {block.category} seed{block.seed} {target} {policy_id}: "
                    f"{res.stop_reason} Q={res.incumbent_q:.4f} "
                    f"({'kayıttan' if reused else f'{res.n_fits} fit'}) · {minutes:.0f} dk")
    return rows
