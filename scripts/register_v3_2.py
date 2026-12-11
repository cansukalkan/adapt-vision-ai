"""v3.2'yi kayda ekler ve etkin yapar: v3 / v3.1 ile AYNI model (pc256) ve AYNI eşikler; kapsül,
fayans ve fermuar için DEC-014 final sonucu eklenir. Böylece 15 ürünün tamamında v3 final
sonucu vardır. Bu üç ürünün final görüntüleri DEC-008'de v1 ile bir kez görülmüştü; kayıtta not
olarak durur.

Çalıştırma: uv run python scripts/register_v3_2.py
"""

from __future__ import annotations

import copy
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
    thresholds = copy.deepcopy(data["versions"]["v3.1"]["thresholds"])
    final = json.loads((root / "docs/results/final_v5.json").read_text("utf-8"))
    for item in final["items"]:
        category = item["category"]
        entry = thresholds[category]
        if abs(entry["value"] - item["at_youden"]["threshold"]) > 1e-9:
            raise SystemExit(f"{category}: kayıt eşiği final paketindekiyle aynı değil")
        entry["final"] = {"run_id": final["run_id"], "auroc": item["image"]["auroc"],
                          "n": item["image"]["n"], **{k: item["at_youden"][k] for k in KEYS}}
        entry["final_note"] = ("DEC-014: v3'ün ilk ve tek final ölçümü. Bu ürünün final "
                               "görüntüleri DEC-008'de v1 ile bir kez görülmüştü (ikinci "
                               "değerlendirme); eşik DEC-010'da dev_search'te seçildi.")
    if "v3.2" not in data["versions"]:
        registry.register_patchcore(
            "v3.2", "pc256", thresholds,
            "v3.1 ile aynı model ve eşikler; DEC-014 ile kapsül, fayans, fermuarın final sonucu "
            "eklendi (15 ürün)", analyzer_paths(settings))
        print(f"Kayda eklendi: v3.2 ({len(thresholds)} ürün)")
    result = registry.promote("v3.2", analyzer_factory=None)
    print(f"Etkin sürüm: {result['from']} → {result['to']} · içerik özeti doğrulandı: "
          f"{result['ok']} ({len(result['checked'])} ürün)")


if __name__ == "__main__":
    main()
