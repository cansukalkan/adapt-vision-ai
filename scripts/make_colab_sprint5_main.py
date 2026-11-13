"""notebooks/colab_sprint5_main.ipynb üretir (PB-33: DEC-005 ana deneyleri)."""

import json
from pathlib import Path

from colab_common import EXTRACT, SETUP

PREPARE = r'''# Ajanlar için yerel LLM paketleri ve kanıt koleksiyonu (ADR-012, DEC-005)
import shutil
import subprocess
from importlib.metadata import version

smi = shutil.which("nvidia-smi")
gpu = subprocess.run([smi, "--query-gpu=name,memory.total", "--format=csv,noheader"],
                     capture_output=True, text=True) if smi else None
print("GPU:", (gpu.stdout.strip() if gpu else "") or "YOK")
assert gpu is not None and gpu.returncode == 0 and gpu.stdout.strip(), (
    "Bu oturuma GPU bağlı değil. Çalışma zamanı > Çalışma zamanını bağlantısını kes ve sil, "
    "sonra T4 GPU ile yeniden bağlanın. Colab GPU kotası dolduysa birkaç saat sonra deneyin.")
# Colab'ın CUDA'lı torch'u korunur: paketler torch'u değiştiremez (kısıt dosyası).
pins = Path("/content/torch_pins.txt")
pins.write_text("".join(f"{p}=={version(p)}\n" for p in ("torch", "torchvision")))
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-c", str(pins),
                "transformers>=4.45", "accelerate", "bitsandbytes"], check=True)
print("torch", version("torch"))
EVIDENCE = Path("/content/evidence.db")
EVIDENCE.unlink(missing_ok=True)
subprocess.run(["adapt", "evidence-index", "--db", str(EVIDENCE)], check=True)
print("hazır")
'''

MAIN = r'''import json
import time

import pandas as pd
import torch

from adapt_vision.agents.advisor import case_advisor
from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.llm import ReplayClient
from adapt_vision.agents.local_llm import LocalHFClient
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.agents.research_tools import PERMISSIONS, ResearchContext, build_research_tools
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.evidence.store import EvidenceStore
from adapt_vision.execution.catalog import catalog_sha256
from adapt_vision.execution.evaluator import CachedEvaluator
from adapt_vision.execution.quality_signal import quality_signal
from adapt_vision.policies.campaign import blocks_from_manifest, run_campaign
from adapt_vision.policies.registry import ADVISOR_MODE
from adapt_vision.storage.events import EventLog

assert torch.cuda.is_available(), "Runtime > Change runtime type > T4 GPU seçin"
FREEZE = json.loads(Path("configs/freeze/protocol_freeze_v1.json").read_text(encoding="utf-8"))
check = subprocess.run([sys.executable, "scripts/freeze_protocol.py", "--check"])
assert check.returncode == 0, "dondurma manifesti güncel değil: koşu başlatılmaz (DEC-005)"
CATALOG = ActionCatalog.model_validate_json(
    Path("configs/action_catalog_v1.json").read_text(encoding="utf-8"))
CACHE = Path(DRIVE) / "cache"
RUNS = Path(DRIVE) / "runs" / "sprint5_main"
REPLAY = Path(DRIVE) / "llm_replay"
RUNS.mkdir(parents=True, exist_ok=True)

tools = ToolGateway(build_research_tools(ResearchContext(contents, CACHE, CATALOG,
                                                         EvidenceStore(EVIDENCE))), PERMISSIONS)
router = ModelRouter.load(Path("configs/agents/models_local.json"))
model_name = router.route("reasoning").models[0]
local = LocalHFClient(model_name=model_name, revision=router.config.revisions[model_name])
gateway = LLMGateway(ReplayClient(REPLAY, local), router, PromptRegistry(Path("configs/prompts")),
                     log=EventLog(RUNS / "llm_calls.jsonl"))
graph = TagGraph.load(Path("configs/agents/tag_graph_v1.json"))

# Sıra (DEC-005 §4): oturum A = capsule seed 1, tile ve metal_nut seed 0;
# oturum B = capsule seed 2, capsule seed 0.
ORDER = [("capsule", 1), ("tile", 0), ("metal_nut", 0), ("capsule", 2), ("capsule", 0)]
blocks = blocks_from_manifest(FREEZE["matrix"]["runs"], ORDER)

rows = run_campaign(
    blocks, catalog=CATALOG, catalog_sha256=catalog_sha256(CATALOG),
    budget=FREEZE["budget"], max_fits=FREEZE["max_fits"], out_root=RUNS,
    summary_path=RUNS / "main_summary.csv",
    make_evaluator=lambda c, s: CachedEvaluator(contents, category=c, seed=s, cache_root=CACHE,
                                                conditions=dev_conditions(), isolate=True),
    make_analyze=lambda c, t: (lambda: quality_signal(contents, category=c, target=t)),
    make_advisor=lambda p, c, t, s, out: case_advisor(
        ADVISOR_MODE[p], category=c, target=t, seed=s, family="patchcore", tools=tools,
        graph=graph, out_root=out, gateway=gateway),
    log=lambda line: print(line, flush=True))
print("BİTTİ · model revizyonu:", local.revision, "· hassasiyet:", local.precision)
pd.DataFrame(rows).round(4)
'''

REPORT = r'''# Kısa özet: bu çıktıyı Claude'a yapıştırın (yalnız dev_search ve token sayıları)
summary = pd.read_csv(RUNS / "main_summary.csv")
table = summary.groupby(["category", "target", "policy"])["incumbent_q"]
print(table.agg(["mean", "std", "count"]).round(4).to_string())
calls = pd.DataFrame([e.attributes for e in EventLog(RUNS / "llm_calls.jsonl").read_all()
                      if e.event_type == "llm.call"])
if not calls.empty:
    print(calls.groupby(["role", "status"]).agg(n=("status", "size"),
                                                giris=("input_tokens", "mean"),
                                                cikis=("output_tokens", "mean")).round(0)
          .to_string())
'''

cells = [
    ("markdown", """# ADAPT-Vision AI — S5C: ana deneyler (PB-33, DEC-005)

**Ne yapar:**
- Dondurulmuş matrisi koşar.
  - **capsule:** 10 politika × 4 hedef × 3 seed.
  - **tile ve metal_nut:** 5 ana politika × 4 hedef × seed 0.
- B3–B5 ajanları Colab GPU'sunda yerel açık modelle çalışır (Qwen2.5-7B, 4-bit).
  API anahtarı gerekmez.

**Nasıl çalıştırılır:** **Tümünü çalıştır** → GitHub token'ı girin → bırakın.
- **Süre:** toplam ~10–12 saat, iki gecede biter. Başında beklemeniz gerekmez;
  bilgisayar uykuya geçmesin.
- **Koparsa ya da ertesi gece:** yine **Tümünü çalıştır**. Biten koşular kayıttan atlanır,
  biten deneyler önbellekten gelir; yalnız eksikler koşar.
- İlerleme satırı `[n/160] kategori seed hedef politika` biçimindedir.

Yalnız `dev_search` kullanılır; `dev_confirm`, final test ve görülmemiş şiddet kullanılmaz.
**Çalışma zamanı:** T4 GPU.
**Önkoşul:** `research_split_mvtec3_v1.zip` Drive'da `adapt-vision/bundles/` altında olmalı.
"""),
    ("code", SETUP),
    ("code", EXTRACT),
    ("code", PREPARE),
    ("code", MAIN),
    ("code", REPORT),
    ("markdown", """## Bittiğinde

Son hücrenin çıktısını Claude'a yapıştırın. Ayrıca "BİTTİ · model revizyonu" satırını iletin.
Bütün dosyalar Drive'da `adapt-vision/runs/sprint5_main/` altındadır.
"""),
]


def _cell(i: int, kind: str, src: str) -> dict:
    cell = {"cell_type": kind, "id": f"cell-{i}", "metadata": {},
            "source": src.strip("\n").splitlines(keepends=True)}
    if kind == "code":
        cell.update(execution_count=None, outputs=[])
    return cell


if __name__ == "__main__":
    for kind, src in cells:
        if kind == "code":
            compile(src, "cell", "exec")  # sözdizimi hatalı notebook üretilmez
    nb = {"cells": [_cell(i, k, s) for i, (k, s) in enumerate(cells)],
          "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                       "kernelspec": {"display_name": "Python 3", "name": "python3"},
                       "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    out = Path(__file__).resolve().parents[1] / "notebooks" / "colab_sprint5_main.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                   newline="\n")
    print(out.name, len(nb["cells"]), "hücre")
