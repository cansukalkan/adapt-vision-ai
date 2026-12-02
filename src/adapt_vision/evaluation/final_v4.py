"""Final v4 (DEC-013): dondurulmuş v3 modeli, final testi hiç açılmamış 9 üründe BİR KEZ.

DEC-008 / DEC-010 altyapısı aynen kullanılır: ayrı final alanı, manifest özeti doğrulaması,
final özelliklerinin proje dışında tutulması, tekil ``final_runs`` kaydı (ikinci çalıştırma
reddedilir) ve aynı ölçücü (``V3FinalScorer``). Paket, final açılmadan şunları sabitler: her ürünün
banka anahtarı (train'den) ve dev_search'te seçilmiş eşikler.
"""

from __future__ import annotations

from typing import Any

from adapt_vision.config import PROJECT_ROOT

PACKAGE_V4_PATH = PROJECT_ROOT / "configs" / "protocol" / "final_v4.json"
CATEGORIES_V4 = ("bottle", "cable", "carpet", "grid", "hazelnut", "leather", "metal_nut",
                 "toothbrush", "transistor")


def build_package_v4(dev: dict[str, Any], bank_keys: dict[str, str], split_sha256: str,
                     final_manifest_sha256: str, decision_commit: str) -> dict[str, Any]:
    cells = {c["category"]: c for c in dev["cells"]}
    missing = [c for c in CATEGORIES_V4 if c not in cells]
    if missing:
        raise ValueError(f"Geliştirme ölçümü eksik: {missing}")
    items = []
    for category in CATEGORIES_V4:
        cell = cells[category]
        if bank_keys[category] != cell["bank_key"]:
            raise ValueError(f"{category}: banka geliştirme ölçümündekiyle aynı değil")
        items.append({
            "item_id": f"pc256|{category}", "model": "pc256", "category": category,
            "role": "ana", "bank_key": bank_keys[category],
            "thresholds": {"youden_dev_search": cell["thresholds"]["youden_dev_search"],
                           "normal_max": cell["thresholds"]["normal_max"]},
            "dev_confirm": {"auroc": cell["dev_confirm"]["auroc"],
                            "balanced_accuracy": cell["confirm_at_youden"]["balanced_accuracy"]},
        })
    return {"package_id": "final_v4", "decision": "DEC-013", "decision_commit": decision_commit,
            "status": "draft", "split_sha256": split_sha256,
            "final_manifest_sha256": final_manifest_sha256,
            "model": {"id": "pc256", "selection": "DEC-010'da seçildi; değişiklik yok"},
            "metrics": {"image": "AUROC + AUPRC, katmanlı bootstrap %95 GA (2.000 tekrar)",
                        "threshold_primary": "dev_search Youden eşiği: doğruluk, dengeli "
                                             "doğruluk (+%95 GA), kesinlik, duyarlılık, "
                                             "özgüllük, F1, karışıklık matrisi",
                        "threshold_secondary": "normal-referans eşiği (kusur görmeden)"},
            "items": items, "frozen": None}
