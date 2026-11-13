"""Token pilotu (girdi tarafı): her rolün gerçek prompt'u Qwen tokenizer'ıyla sayılır.

Model ağırlıkları indirilmez; üretim yapılmaz. Sayım LocalHFClient ile aynı sohbet şablonuyla
yapılır; sonra bilinçli hata verilir ve geçit kural fallback'ine düşer (çıktı ölçülmez).
"""
import csv
import sys
from pathlib import Path

from transformers import AutoTokenizer

from adapt_vision.agents import local_llm
from adapt_vision.interfaces.cli import app

REV = "a09a35458c702b33eeacc393d103063234e8bc28"
tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-7B-Instruct", revision=REV)
rows: list[dict] = []
current = {"target": None}


def _load(self):
    self.revision, self.precision = REV, "tokenizer-only"

    def generate(system, user, max_tokens):
        text = tok.apply_chat_template([{"role": "system", "content": system},
                                        {"role": "user", "content": user}],
                                       tokenize=False, add_generation_prompt=True)
        rows.append({"target": current["target"], "input_tokens": len(tok(text).input_ids),
                     "max_output_tokens": max_tokens, "head": user[:60].replace("\n", " ")})
        raise RuntimeError("yalnız sayım")
    return generate


local_llm.LocalHFClient._load = _load
W = Path("C:/adapt-data/work")
for target in ("clean", "lighting", "blur", "resolution"):
    current["target"] = target
    try:
        app(["agent-case", "--bundle-dir", str(W / "bundle"), "--category", "capsule",
             "--target", target, "--cache-dir", str(W / "cache"),
             "--out", str(W / "prompt_count" / target), "--llm", "local",
             "--replay-dir", str(W / "prompt_count_replay")], standalone_mode=False)
    except SystemExit:
        pass
out = W / "prompt_count" / "prompt_tokens.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("SATIR", len(rows), out, file=sys.stderr)
