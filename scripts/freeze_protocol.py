"""Protokol dondurma manifesti (needs §11.4 `protocol_frozen`, §22 H9; DEC-005).

Ana deneyleri etkileyen her şeyin SHA-256'sı tek dosyada tutulur:
- katalog, D-BADE parametreleri, TAG grafı, model zinciri ve sürüm pini;
- bütün prompt'lar; protokol ve karar belgeleri;
- deney kodu (arayüz hariç paketler).

Satır sonları LF'ye normalleştirilir; Windows ve Colab aynı hash'i üretir.

Kullanım:
- `python scripts/freeze_protocol.py` manifesti yazar.
- `--check` manifest güncel değilse 1 döndürür. Test aynı denetimi yapar; donmuş bir dosya
  sessizce değişemez. Değişiklik yeni DEC ve yeni dondurma sürümü gerektirir.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "configs" / "freeze" / "protocol_freeze_v1.json"
FILES = [
    "configs/action_catalog_v1.json", "configs/policies/dbade_v1.json",
    "configs/agents/tag_graph_v1.json", "configs/agents/models_local.json",
    "docs/protocol.md", "docs/decisions/DEC-003-catalog-budget-tolerances.md",
    "docs/decisions/DEC-004-policy-run-protocol.md",
    "docs/decisions/DEC-005-freeze-dbade-agent-baselines.md",
]
CODE_PACKAGES = ("agents", "data", "domain", "evidence", "execution", "policies", "storage",
                 "vision")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def manifest() -> dict:
    prompts = sorted((ROOT / "configs" / "prompts").rglob("*.json"))
    code = sorted(p for pkg in CODE_PACKAGES
                  for p in (ROOT / "src" / "adapt_vision" / pkg).rglob("*.py"))
    code_lines = "".join(f"{p.relative_to(ROOT).as_posix()} {digest(p)}\n" for p in code)
    return {
        "version": "protocol_freeze_v1",
        "decision": "docs/decisions/DEC-005-freeze-dbade-agent-baselines.md",
        "files": {f: digest(ROOT / f) for f in FILES},
        "prompts": {p.relative_to(ROOT).as_posix(): digest(p) for p in prompts},
        "code": {"packages": list(CODE_PACKAGES), "n_files": len(code),
                 "sha256": hashlib.sha256(code_lines.encode()).hexdigest()},
        "matrix": {
            "categories": ["tile", "capsule", "metal_nut"],
            "targets": ["clean", "lighting", "blur", "resolution"],
            "seeds": [0, 1, 2], "family": "patchcore",
            "e_axis": {"policies": ["e0", "e1", "e2", "b0", "b5"],
                       "categories": ["tile", "capsule", "metal_nut"]},
            "b_axis": {"policies": ["b0", "b1", "b2", "b3", "b4", "b5", "b6"],
                       "categories": ["capsule"]},
            "aliases": {"e3": "b0", "e4": "b5"},
            "efficientad_reference": "E0 yalnız (DEC-003 §1); seed 1–2 ek koşu",
            "split": "dev_search", "severities": [1, 2],
        },
        "budget": {"gpu_seconds": 7200.0, "llm_input_tokens": 60000.0,
                   "llm_output_tokens": 60000.0},
        "max_fits": 8,
        "tolerances": {"min_gain": 0.005, "clean_regression": 0.01, "aupro_drop": 0.02,
                       "patience": 3},
        "llm": {"model": "Qwen/Qwen2.5-7B-Instruct",
                "revision": "a09a35458c702b33eeacc393d103063234e8bc28",
                "precision": "nf4 (Colab T4)", "decoding": "greedy"},
    }


if __name__ == "__main__":
    current = manifest()
    if "--check" in sys.argv:
        saved = json.loads(OUT.read_text(encoding="utf-8"))
        stale = sorted(k for k in current if current[k] != saved.get(k))
        if stale:
            print("dondurma manifesti güncel değil:", stale)
            sys.exit(1)
        sys.exit(0)
    OUT.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                   newline="\n")
    print(OUT.relative_to(ROOT).as_posix(), current["code"])
