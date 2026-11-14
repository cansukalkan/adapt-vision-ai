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
OUT = ROOT / "configs" / "freeze" / "protocol_freeze_v2.json"
CATALOG = "configs/action_catalog_v2.json"
T4_CATALOG = "configs/action_catalog_v1.json"  # DEC-003 bütçesinin referansı
FILES = [
    CATALOG, T4_CATALOG, "configs/policies/dbade_v2.json",
    "configs/agents/tag_graph_v1.json", "configs/agents/models_cpu.json",
    "docs/protocol.md", "docs/decisions/DEC-003-catalog-budget-tolerances.md",
    "docs/decisions/DEC-004-policy-run-protocol.md",
    "docs/decisions/DEC-005-freeze-dbade-agent-baselines.md",
    "docs/decisions/DEC-006-local-cpu-platform.md",
]
CODE_PACKAGES = ("agents", "data", "domain", "evidence", "execution", "policies", "storage",
                 "vision")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def fit_upper_sum(path: str, key: str) -> float:
    actions = json.loads((ROOT / path).read_text(encoding="utf-8"))["actions"]
    return sum(a["upper_cost"].get(key, 0.0) for a in actions
               if a["family"] in ("D", "M") and a.get("model_family") in (None, "patchcore"))


def wall_budget() -> float:
    """DEC-006 §3: DEC-003'ün 2 GPU-saatlik bütçesi, yerel eylem maliyetleriyle aynı sıkılıkta.

    B_wall = 7200 × Σ(v2 fit eylemi duvar-saati üst tahmini) / Σ(v1 fit eylemi GPU üst tahmini)
    """
    ratio = fit_upper_sum(CATALOG, "wall_seconds") / fit_upper_sum(T4_CATALOG, "gpu_seconds")
    return round(7200.0 * ratio, 1)


def manifest() -> dict:
    models = json.loads((ROOT / "configs" / "agents" / "models_cpu.json")
                        .read_text(encoding="utf-8"))
    model = models["tiers"]["reasoning"][0]
    prompts = sorted((ROOT / "configs" / "prompts").rglob("*.json"))
    code = sorted(p for pkg in CODE_PACKAGES
                  for p in (ROOT / "src" / "adapt_vision" / pkg).rglob("*.py"))
    code_lines = "".join(f"{p.relative_to(ROOT).as_posix()} {digest(p)}\n" for p in code)
    return {
        "version": "protocol_freeze_v2",
        "decision": "docs/decisions/DEC-006-local-cpu-platform.md",
        "supersedes": "configs/freeze/protocol_freeze_v1.json (Colab T4; koşulmadı)",
        "catalog": CATALOG,
        "files": {f: digest(ROOT / f) for f in FILES},
        "prompts": {p.relative_to(ROOT).as_posix(): digest(p) for p in prompts},
        "code": {"packages": list(CODE_PACKAGES), "n_files": len(code),
                 "sha256": hashlib.sha256(code_lines.encode()).hexdigest()},
        "matrix": {
            "categories": ["tile", "capsule", "metal_nut"],
            "targets": ["clean", "lighting", "blur", "resolution"],
            "family": "patchcore",
            "runs": [
                {"categories": ["capsule"], "seeds": [0, 1, 2],
                 "policies": ["e0", "e1", "e2", "b0", "b1", "b2", "b3", "b4", "b5", "b6"]},
                {"categories": ["tile", "metal_nut"], "seeds": [0],
                 "policies": ["e0", "e1", "e2", "b0", "b5"]}],
            "efficientad_reference": "E0 yalnız, S3 seed 0 (DEC-003 §1); ek koşu yok",
            "split": "dev_search", "severities": [1, 2],
        },
        "budget": {"wall_seconds": wall_budget(), "llm_input_tokens": 60000.0,
                   "llm_output_tokens": 60000.0},
        "platform": "Intel Core Ultra 7 155H, 32 GB, CPU (torch CPU); GPU yok",
        "max_fits": 8,
        "tolerances": {"min_gain": 0.005, "clean_regression": 0.01, "aupro_drop": 0.02,
                       "patience": 3},
        "llm": {"model": model, "dir": models["local"]["dir"], "file": models["local"]["file"],
                "gguf_sha256": models["revisions"][model], "runtime": "llama.cpp (CPU)",
                "decoding": "greedy, JSON şeması dilbilgisiyle kısıtlı"},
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
