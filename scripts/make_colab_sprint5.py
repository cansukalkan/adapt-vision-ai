"""notebooks/colab_sprint5_validation.ipynb üretir (S5.0: politika doğrulaması + token pilotu)."""

import json
from pathlib import Path

from colab_common import EXTRACT, SETUP

VALIDATE = r'''import pandas as pd
import torch

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.policy import PolicyRunSpec
from adapt_vision.execution.catalog import catalog_sha256
from adapt_vision.execution.evaluator import CachedEvaluator
from adapt_vision.execution.quality_signal import quality_signal
from adapt_vision.policies.registry import build_policy
from adapt_vision.policies.runner import run_policy

assert torch.cuda.is_available(), "Runtime > Change runtime type > GPU seçin"
CATALOG = ActionCatalog.model_validate_json(
    Path("configs/action_catalog_v1.json").read_text(encoding="utf-8"))
CACHE = Path(DRIVE) / "cache"
RUNS = Path(DRIVE) / "runs" / "sprint5_validation_capsule_seed0"
evaluate = CachedEvaluator(contents, category="capsule", seed=0, cache_root=CACHE,
                           conditions=dev_conditions(), isolate=True)
rows = []
for target in ("clean", "lighting", "blur", "resolution"):
    for policy_id in ("e0", "e1", "e2", "b0", "b1", "b2", "b6"):
        spec = PolicyRunSpec(policy_id=policy_id, family="patchcore", category="capsule",
                             target=target, seed=0, catalog_sha256=catalog_sha256(CATALOG),
                             budget={"gpu_seconds": 7200.0})
        res = run_policy(spec, build_policy(policy_id), catalog=CATALOG, evaluate=evaluate,
                         out_dir=RUNS / target / policy_id,
                         analyze=lambda t=target: quality_signal(contents, category="capsule",
                                                                 target=t))
        rows.append({"target": target, "policy": policy_id, "initial_q": res.initial_q,
                     "incumbent_q": res.incumbent_q, "gain": res.incumbent_q - res.initial_q,
                     "n_fits": res.n_fits, "stop": res.stop_reason,
                     "gpu_s": res.spent["gpu_seconds"],
                     "actions": ",".join(res.incumbent_action_ids) or "-"})
        print(target, policy_id, res.stop_reason, round(res.incumbent_q, 4), flush=True)
summary = pd.DataFrame(rows)
summary.to_csv(RUNS / "validation_summary.csv", index=False)
print("benzersiz deney:", sum(1 for _ in (CACHE / "capsule" / "seed0").iterdir()))
summary.round(4)
'''

TOKENS = r'''# Token pilotu (DEC-003 §6, ADR-012): yerel açık model; API anahtarı gerekmez.
# Doğrulama hücresinden bağımsız: yalnız kurulum + paket hücrelerinden sonra da koşar.
import json
import subprocess

import pandas as pd

from adapt_vision.storage.events import EventLog

CACHE = Path(DRIVE) / "cache"

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers>=4.45",
                "accelerate", "bitsandbytes"], check=True)
CASES = Path(DRIVE) / "runs" / "sprint5_agent_pilot_capsule_seed0"
REPLAY = Path(DRIVE) / "llm_replay"
revisions = set()
for target in ("clean", "lighting", "blur", "resolution"):
    done = subprocess.run([
        "adapt", "agent-case", "--bundle-dir", "/content/bundle", "--category", "capsule",
        "--target", target, "--cache-dir", str(CACHE), "--out", str(CASES / target),
        "--llm", "local", "--replay-dir", str(REPLAY)], capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"{target}: agent-case başarısız\n{done.stderr[-2000:]}")
    summary = json.loads(done.stdout)
    revisions.add(summary["llm_revision"])
    print(target, summary["active"], summary["plan"], flush=True)
print("model revizyonu:", revisions)
calls = [{"target": t, **e.attributes}
         for t in ("clean", "lighting", "blur", "resolution")
         for e in EventLog(CASES / t / "trace.jsonl").read_all() if e.event_type == "llm.call"]
llm = pd.DataFrame(calls)
llm.to_csv(CASES / "llm_calls.csv", index=False)
llm[["target", "role", "status", "model_used", "input_tokens", "output_tokens", "attempts"]]
'''

cells = [
    ("markdown", """# ADAPT-Vision AI — S5.0: politika doğrulaması ve token pilotu (dev_search)

**Ne yapar:**
1. Paketi açar ve doğrular.
2. **Politika doğrulaması (needs §12.2).** Capsule'da 7 baseline politika (E0, E1, E2, B0, B1, B2,
   B6) × 4 hedef (temiz, ışık, blur, çözünürlük), seed 0. Ortak önbellek kullanılır; deneyler ayrı
   süreçte, zaman aşımıyla koşar.
3. **Token pilotu (DEC-003 §6, ADR-012).** 4 hedefte ajan teşhis döngüsü, Colab GPU'sunda yerel
   açık model (Qwen2.5-7B-Instruct, 4-bit) ile koşar. API anahtarı gerekmez. Yanıtlar yeniden
   üretim için Drive'a kaydedilir.

- Yalnız `dev_search` kullanılır; `dev_confirm` ve görülmemiş şiddet (3) kullanılmaz.
- **Süre tahmini (S3 pilot maliyetiyle):** 25–45 benzersiz deney × ~200–450 s ≈ **2–4 saat** (T4).
  Token pilotu: model indirme + 4 vaka ≈ 15–20 dk.
- Oturum koparsa **Run all** yeterlidir; tamamlanan deneyler ve politika kararları önbellekten
  yeniden oynatılır.

**Önkoşul:** `research_split_mvtec3_v1.zip` Drive'da `adapt-vision/bundles/` altında olmalı;
API anahtarı gerekmez.
**Çalışma zamanı:** T4 GPU.
"""),
    ("code", SETUP),
    ("code", EXTRACT),
    ("code", VALIDATE),
    ("code", TOKENS),
    ("markdown", """## Sonraki adım

Claude'a şunları iletin:
1. Doğrulama tablosu (`validation_summary.csv`, yukarıda yazdırılan);
2. "benzersiz deney" satırı;
3. LLM çağrı tablosu (`llm_calls.csv`, son hücre).

Ayrıca "model revizyonu" satırını iletin. Tablolarda yalnız `dev_search` geliştirme sonuçları ve
token sayıları vardır.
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
    out = Path(__file__).resolve().parents[1] / "notebooks" / "colab_sprint5_validation.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                   newline="\n")
    print(out.name, len(nb["cells"]), "hücre")
