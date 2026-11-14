"""DEC-006 ana deney kampanyası: bu bilgisayarda (CPU), arka planda, kaldığı yerden sürer.

İki tur yapılır:
1. LLM gerektirmeyen politikalar (e0, e1, e2, b0, b1, b2, b6), bütün bloklarda.
2. Ajan politikaları (b3, b4, b5): GGUF model ve kanıt koleksiyonuyla.

Politikalar birbirinden bağımsızdır (DEC-004). Sıra sonucu değiştirmez; ortak önbellek ikinci
turu hızlandırır.

Kullanım:
    python scripts/run_campaign_local.py [--work C:/adapt-data/work] [--only core|agents]

Biten koşular atlanır. Kopmadan sonra aynı komut yeterlidir. Dondurma manifesti güncel değilse
koşu başlamaz.
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDER = [("capsule", 0), ("capsule", 1), ("capsule", 2), ("tile", 0), ("metal_nut", 0)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, default=Path("C:/adapt-data/work"))
    parser.add_argument("--only", choices=("core", "agents"), default=None)
    args = parser.parse_args()
    check = subprocess.run([sys.executable, str(ROOT / "scripts" / "freeze_protocol.py"),
                            "--check"])
    if check.returncode != 0:
        sys.exit("dondurma manifesti güncel değil: koşu başlatılmaz (DEC-006)")

    from adapt_vision.agents.advisor import case_advisor
    from adapt_vision.agents.gateway import LLMGateway
    from adapt_vision.agents.llm import ReplayClient
    from adapt_vision.agents.local_llm import LlamaCppClient
    from adapt_vision.agents.models import ModelRouter
    from adapt_vision.agents.prompts import PromptRegistry
    from adapt_vision.agents.research_tools import (
        PERMISSIONS,
        ResearchContext,
        build_research_tools,
    )
    from adapt_vision.agents.routing import TagGraph
    from adapt_vision.agents.tools import ToolGateway
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.data.corruptions import dev_conditions
    from adapt_vision.domain.actions import ActionCatalog
    from adapt_vision.evidence.store import EvidenceStore
    from adapt_vision.execution.catalog import catalog_sha256
    from adapt_vision.execution.evaluator import CachedEvaluator
    from adapt_vision.execution.quality_signal import quality_signal
    from adapt_vision.policies.campaign import Block, blocks_from_manifest, run_campaign
    from adapt_vision.policies.registry import ADVISOR_MODE, AGENT_POLICIES
    from adapt_vision.storage.events import EventLog

    freeze = json.loads((ROOT / "configs" / "freeze" / "protocol_freeze_v2.json")
                        .read_text(encoding="utf-8"))
    catalog = ActionCatalog.model_validate_json(
        (ROOT / freeze["catalog"]).read_text(encoding="utf-8"))
    work = args.work
    contents = open_bundle(work / "bundle")
    cache, runs = work / "cache_v2", work / "runs_v2"
    runs.mkdir(parents=True, exist_ok=True)
    log_file = (runs / "campaign.log").open("a", encoding="utf-8")

    def log(line: str) -> None:
        stamped = f"{datetime.now():%Y-%m-%d %H:%M:%S} {line}"
        print(stamped, flush=True)
        log_file.write(stamped + "\n")
        log_file.flush()

    blocks = blocks_from_manifest(freeze["matrix"]["runs"], ORDER)
    common = dict(catalog=catalog, catalog_sha256=catalog_sha256(catalog),
                  budget=freeze["budget"], max_fits=freeze["max_fits"], out_root=runs,
                  make_evaluator=lambda c, s: CachedEvaluator(
                      contents, category=c, seed=s, cache_root=cache,
                      conditions=dev_conditions(), isolate=True),
                  make_analyze=lambda c, t: (lambda: quality_signal(contents, category=c,
                                                                     target=t)),
                  log=log)

    def subset(agentic: bool) -> list[Block]:
        out = []
        for b in blocks:
            chosen = tuple(p for p in b.policies if (p in AGENT_POLICIES) == agentic)
            if chosen:
                out.append(Block(b.category, b.seed, chosen, b.targets))
        return out

    if args.only in (None, "core"):
        log("TUR 1: LLM gerektirmeyen politikalar")
        run_campaign(subset(False), summary_path=runs / "summary_core.csv",
                     make_advisor=lambda *a: None, **common)

    if args.only in (None, "agents"):
        llm = freeze["llm"]
        weights = work.parent / "models" / llm["dir"] / llm["file"]
        if not weights.exists():
            sys.exit(f"LLM ağırlığı yok: {weights} (indirme bitince --only agents)")
        evidence = work / "evidence.db"
        if not evidence.exists():
            adapt = Path(sys.executable).parent / "adapt"
            subprocess.run([str(adapt), "evidence-index", "--db", str(evidence)], check=True,
                           cwd=ROOT)
        tools = ToolGateway(build_research_tools(ResearchContext(
            contents, cache, catalog, EvidenceStore(evidence))), PERMISSIONS)
        router = ModelRouter.load(ROOT / "configs" / "agents" / "models_cpu.json")
        name = router.route("reasoning").models[0]
        client = LlamaCppClient(model_name=name, model_path=weights,
                                revision=router.config.revisions[name])
        gateway = LLMGateway(ReplayClient(work / "llm_replay_v2", client), router,
                             PromptRegistry(ROOT / "configs" / "prompts"),
                             log=EventLog(runs / "llm_calls.jsonl"))
        graph = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
        log("TUR 2: ajan politikaları (b3, b4, b5)")
        run_campaign(subset(True), summary_path=runs / "summary_agents.csv",
                     make_advisor=lambda p, c, t, s, out: case_advisor(
                         ADVISOR_MODE[p], category=c, target=t, seed=s, family="patchcore",
                         tools=tools, graph=graph, out_root=out, gateway=gateway), **common)
        log(f"model sürümü (GGUF SHA-256): {client.revision}")
    log("KAMPANYA BİTTİ")


if __name__ == "__main__":
    main()
