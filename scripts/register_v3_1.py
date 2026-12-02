"""v3.1'i kayda ekler ve etkin yapar: v3 ile AYNI model (pc256); DEC-013'ün 9 ürünü için ön kayıtlı
eşikler ve final_v4 metrikleri eklenir. Metal somunun işletim eşiği ön kayıtlı eşikle değişir.

Çalıştırma: uv run python scripts/register_v3_1.py
"""

from __future__ import annotations

import json

from adapt_vision.config import get_settings
from adapt_vision.execution.worker import analyzer_paths
from adapt_vision.vision import registry

KEYS = ("balanced_accuracy", "accuracy", "precision", "recall", "specificity", "f1",
        "always_defect_accuracy")


def main() -> None:
    settings = get_settings()
    root = settings.project_root
    data = registry.load()
    thresholds = dict(data["versions"]["v3"]["thresholds"])
    dev = json.loads((root / "reports/model_search/v4_dev.json").read_text("utf-8"))
    final = json.loads((root / "docs/results/final_v4.json").read_text("utf-8"))
    final_by = {i["category"]: i for i in final["items"]}
    for cell in dev["cells"]:
        category, conf, m = cell["category"], cell["dev_confirm"], cell["confirm_at_youden"]
        f = final_by[category]
        thresholds[category] = {
            "value": cell["thresholds"]["youden_dev_search"], "source": "dev_search_youden",
            "preregistered": "DEC-013",
            "dev_confirm": {"auroc": conf["auroc"], "n": conf["n"],
                            "n_anomalous": conf["n_anomalous"], "n_normal": conf["n_normal"],
                            **{k: m[k] for k in KEYS},
                            "auroc_ci95": [conf["auroc_ci95"]["low"], conf["auroc_ci95"]["high"]]},
            "final": {"run_id": final["run_id"], "auroc": f["image"]["auroc"],
                      "n": f["image"]["n"], **{k: f["at_youden"][k] for k in KEYS}},
        }
    if "v3.1" not in data["versions"]:
        registry.register_patchcore(
            "v3.1", "pc256", thresholds,
            "v3 ile aynı model; DEC-013 ile 9 ürünün ön kayıtlı eşiği ve final sonucu eklendi",
            analyzer_paths(settings))
        print(f"Kayda eklendi: v3.1 ({len(thresholds)} ürün)")
    result = registry.promote("v3.1", analyzer_factory=None)
    print(f"Etkin sürüm: {result['from']} → {result['to']} · içerik özeti doğrulandı: "
          f"{result['ok']} ({len(result['checked'])} ürün)")


if __name__ == "__main__":
    main()
