"""Final v5 (DEC-014): dondurulmuş v3 modeli kapsül, fayans ve fermuarda BİR KEZ.

Bu üç ürünün final görüntüleri DEC-008'de v1 ile bir kez görüldü; v3 bunlarda hiç ölçülmedi.
Eşikler DEC-010'da dev_search'te seçildi (``reports/model_search/v3_search.json``) ve o tarihten
beri değişmedi. Altyapı DEC-010/DEC-013 ile aynıdır: ayrı final alanı, manifest özeti, tekil
``final_runs`` kaydı (ikinci çalıştırma reddedilir), aynı ölçücü (``V3FinalScorer``).
"""

from __future__ import annotations

from typing import Any

from adapt_vision.config import PROJECT_ROOT

PACKAGE_V5_PATH = PROJECT_ROOT / "configs" / "protocol" / "final_v5.json"
CATEGORIES_V5 = ("capsule", "tile", "zipper")


def build_package_v5(search: dict[str, Any], bank_keys: dict[str, str], split_sha256: str,
                     final_manifest_sha256: str, decision_commit: str) -> dict[str, Any]:
    """``search``: DEC-010 aday araması (v3_search.json); yalnız pc256 hücreleri kullanılır."""
    cells = {c["category"]: c for c in search["cells"] if c.get("candidate") == "pc256"}
    missing = [c for c in CATEGORIES_V5 if c not in cells]
    if missing:
        raise ValueError(f"DEC-010 geliştirme ölçümü eksik: {missing}")
    items = []
    for category in CATEGORIES_V5:
        cell = cells[category]
        items.append({
            "item_id": f"pc256|{category}", "model": "pc256", "category": category,
            "role": "ana", "bank_key": bank_keys[category],
            "thresholds": {"youden_dev_search": cell["thresholds"]["youden_dev_search"],
                           "normal_max": cell["thresholds"]["normal_max"]},
            "dev_confirm": {"auroc": cell["dev_confirm"]["auroc"],
                            "balanced_accuracy": cell["confirm_at_youden"]["balanced_accuracy"]},
            "prior_final_exposure": "DEC-008: bu ürünün final görüntüleri v1 ile bir kez ölçüldü",
        })
    return {"package_id": "final_v5", "decision": "DEC-014", "decision_commit": decision_commit,
            "status": "draft", "split_sha256": split_sha256,
            "final_manifest_sha256": final_manifest_sha256,
            "model": {"id": "pc256", "selection": "DEC-010'da seçildi; değişiklik yok"},
            "metrics": {"image": "AUROC + AUPRC, katmanlı bootstrap %95 GA (2.000 tekrar)",
                        "threshold_primary": "dev_search Youden eşiği (DEC-010): doğruluk, "
                                             "dengeli doğruluk (+%95 GA), kesinlik, duyarlılık, "
                                             "özgüllük, F1, karışıklık matrisi",
                        "threshold_secondary": "normal-referans eşiği (kusur görmeden)"},
            "items": items, "frozen": None}
