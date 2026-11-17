"""Muayene modeli v3 final değerlendirmesi (DEC-010 §1): vida, hap, ahşap final testi BİR KEZ.

DEC-008 altyapısını kullanır: ayrı final alanı, manifest özeti doğrulaması, final özelliklerinin
proje dışında (``final_root/cache``) tutulması ve tekil ``final_runs`` kaydı (ikinci çalıştırma
reddedilir). Paket, final açılmadan önce şunları sabitler:

- seçilen model (``pc256``) ve her kategorinin banka anahtarı (yalnız ``train``'den kurulmuş);
- eşikler: ``dev_search``'te seçilmiş Youden eşiği (ana) ve normal-referans eşiği (ikincil);
- karşılaştırma: aynı kuralla eşiklenmiş v1 modeli.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from adapt_vision.config import PROJECT_ROOT
from adapt_vision.evaluation.metrics import bootstrap_auroc_ci, image_metrics
from adapt_vision.evaluation.thresholds import (
    bootstrap_balanced_accuracy_ci,
    threshold_metrics,
)

PACKAGE_V3_PATH = PROJECT_ROOT / "configs" / "protocol" / "final_v3.json"
CATEGORIES_V3 = ("screw", "pill", "wood")
CHOSEN = "pc256"


def build_package_v3(search: dict[str, Any], bank_keys: dict[tuple[str, str], str],
                     split_sha256: str, final_manifest_sha256: str,
                     dec010_commit: str) -> dict[str, Any]:
    if search["selection"]["chosen"] != CHOSEN:
        raise ValueError("Seçim sonucu DEC-010 aramasıyla uyuşmuyor.")
    cells = {(c["candidate"], c["category"]): c for c in search["cells"]}
    items = []
    for category in CATEGORIES_V3:
        for candidate, role in ((CHOSEN, "ana"), ("v1", "karşılaştırma")):
            cell = cells[(candidate, category)]
            items.append({
                "item_id": f"{candidate}|{category}", "model": candidate, "category": category,
                "role": role, "bank_key": bank_keys[(candidate, category)],
                "thresholds": {"youden_dev_search": cell["thresholds"]["youden_dev_search"],
                               "normal_max": cell["thresholds"]["normal_max"]},
                "dev_confirm": {"auroc": cell["dev_confirm"]["auroc"],
                                "balanced_accuracy":
                                    cell["confirm_at_youden"]["balanced_accuracy"]},
            })
    return {
        "package_id": "final_v3", "decision": "DEC-010", "decision_commit": dec010_commit,
        "status": "draft", "split_sha256": split_sha256,
        "final_manifest_sha256": final_manifest_sha256,
        "model": {"id": CHOSEN, "selection": search["selection"]["reason"]},
        "metrics": {
            "image": "AUROC + AUPRC, katmanlı bootstrap %95 GA (2.000 tekrar)",
            "threshold_primary": "dev_search Youden eşiği: doğruluk, dengeli doğruluk (+%95 GA), "
                                 "kesinlik, duyarlılık, özgüllük, F1, karışıklık matrisi",
            "threshold_secondary": "normal-referans eşiği (kusur görmeden)",
        },
        "items": items, "frozen": None,
    }


class V3FinalScorer:
    """Paket maddesini final görüntülerinde ölçer. Banka anahtarı paketle uyuşmazsa durur."""

    def __init__(self, final_root: Path, entries_for, model_for):
        self.final_root = final_root
        self.entries_for = entries_for            # kategori → [(göreli yol, split kaydı)]
        self.model_for = model_for                # (model, kategori) → (skorlayıcı, banka anahtarı)

    def evaluate(self, item: dict[str, Any]) -> dict[str, Any]:
        score_fn, key = self.model_for(item["model"], item["category"])
        if key != item["bank_key"]:
            raise RuntimeError(f"{item['item_id']}: banka anahtarı paketle uyuşmuyor "
                               f"({key} ≠ {item['bank_key']}).")
        labels, scores, defects = [], [], []
        for relative, entry in self.entries_for(item["category"]):
            path = self.final_root / "mvtec_ad" / relative
            scores.append(float(score_fn(path)))
            labels.append(int(entry["is_anomaly"]))
            defects.append(entry["defect_type"])
        youden = item["thresholds"]["youden_dev_search"]
        at_youden = threshold_metrics(labels, scores, youden)
        at_youden["balanced_accuracy_ci95"] = bootstrap_balanced_accuracy_ci(labels, scores,
                                                                             youden)
        groups: dict[str, list[int]] = defaultdict(list)
        for i, defect in enumerate(defects):
            groups[defect].append(i)
        normals = groups.pop("good", [])
        by_defect = {d: {"n": len(idx), "recall": sum(scores[i] > youden for i in idx) / len(idx),
                         "auroc": image_metrics([labels[i] for i in normals + idx],
                                                [scores[i] for i in normals + idx])["auroc"]}
                     for d, idx in sorted(groups.items())}
        return {
            "item_id": item["item_id"], "model": item["model"], "category": item["category"],
            "role": item["role"], "bank_key": key,
            "image": {**image_metrics(labels, scores),
                      "auroc_ci95": bootstrap_auroc_ci(labels, scores)},
            "at_youden": at_youden,
            "at_normal_max": threshold_metrics(labels, scores, item["thresholds"]["normal_max"]),
            "by_defect": by_defect,
            "scores": [{"defect": d, "y": y, "s": round(s, 5)}
                       for d, y, s in zip(defects, labels, scores, strict=True)],
        }
