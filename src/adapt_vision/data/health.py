"""Veri sağlığı taraması (Veri Uzmanı; needs §6.1, FR-02, FR-03, FR-07).

Bir kategorinin araştırmaya açık bütün görüntülerine (train, dev_search, dev_confirm) şunlar
uygulanır. Final test görüntülerine hiç dokunulmaz.

| Kontrol | Sorun türü | Önem | Karar |
|---|---|---|---|
| Dosya açılamıyor | ``decode_error`` | engelleyici | karantina |
| Boyut kategorinin olağan boyutundan farklı | ``unexpected_size`` | engelleyici | karantina |
| Bulanık / çok karanlık / çok parlak / düşük kontrast | ``blur_warning`` vb. | uyarı | işaretle |
| Yakın tekrar, aynı bölmede | ``near_duplicate`` | bilgi | işaretle |
| Yakın tekrar, **farklı bölmelerde** | ``split_conflict`` | engelleyici | karantina |

Yakın tekrar ölçüsü bir kategoride ayırt edici değilse (görüntülerin %25'inden fazlası "tekrar"
çıkıyorsa) bulgular engelleyici sayılmaz; özet ``near_duplicate.reliable = False`` ve en yakın
20 çift raporlanır. Birebir aynı dosyalar (SHA-256) split'te zaten tek gruptur.

Karantina bir kayıttır: ham dosya taşınmaz veya silinmez (needs §6.1 "kalite alarmı tek
başına silme nedeni değil"). Engelleyici sorun varken deney başlatılmaz.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np
from PIL import Image, UnidentifiedImageError

from adapt_vision.agents.data_checks import QUALITY_RULES_VERSION, measure_quality, quality_flags
from adapt_vision.data.phash import HASH_VERSION, calibrate_threshold, pairwise, thumbnail_vector
from adapt_vision.data.split_guard import RESEARCH_PARTITIONS, SplitGuard

HEALTH_VERSION = f"health-v2+{QUALITY_RULES_VERSION}+{HASH_VERSION}"
UNRELIABLE_PARTNER_RATIO = 0.25  # görüntülerin dörtte birinden fazlası "tekrar" çıkarsa ölçü güvenilmez


def _issue(path: str, partition: str, issue_type: str, severity: str, disposition: str,
           measurement: dict[str, Any]) -> dict[str, Any]:
    return {"image_path": path, "partition": partition, "issue_type": issue_type,
            "severity": severity, "disposition": disposition, "measurement": measurement}


def run_health(guard: SplitGuard, category: str) -> dict[str, Any]:
    entries = []
    issues: list[dict[str, Any]] = []
    for path in guard.research_paths(category, RESEARCH_PARTITIONS):
        relative = path.relative_to(guard.raw_root).as_posix()
        partition = guard.split.partition_of(relative)
        try:
            with Image.open(path) as image:
                image.load()
                rgb = image.convert("RGB")
        except (UnidentifiedImageError, OSError) as exc:
            issues.append(_issue(relative, partition, "decode_error", "blocking", "quarantined",
                                 {"reason": str(exc)[:200]}))
            continue
        entries.append({"path": relative, "partition": partition, "size": rgb.size,
                        "vector": thumbnail_vector(rgb), "quality": measure_quality(rgb)})

    sizes = Counter(e["size"] for e in entries)
    typical = sizes.most_common(1)[0][0] if sizes else None
    for entry in entries:
        if entry["size"] != typical:
            issues.append(_issue(entry["path"], entry["partition"], "unexpected_size", "blocking",
                                 "quarantined", {"size": list(entry["size"]),
                                                 "typical": list(typical)}))
        for flag in quality_flags(entry["quality"]):
            issues.append(_issue(entry["path"], entry["partition"], flag, "warning", "flagged",
                                 entry["quality"]))

    # Yakın tekrarlar: eşik kategorinin kendi eğitim görüntülerinden ayarlanır (bkz. phash.py).
    train_paths = [guard.raw_root / e["path"] for e in entries if e["partition"] == "train"]
    calibration = calibrate_threshold(train_paths) if train_paths else {"threshold": 0.0}
    threshold = calibration["threshold"]
    near_dup = {"reliable": True, "images_with_partner_ratio": 0.0, "closest_pairs": []}
    if len(entries) > 1:
        matrix = pairwise(np.stack([e["vector"] for e in entries]))
        np.fill_diagonal(matrix, np.inf)
        ratio = float((matrix.min(axis=1) <= threshold).mean())
        near_dup["images_with_partner_ratio"] = round(ratio, 4)
        # Görüntülerin çok büyük kısmı "tekrar" çıkıyorsa ölçü bu kategoride ayırt edici değildir
        # (ör. capsule: aynı açı ve arka planla çekilmiş, neredeyse özdeş fotoğraflar).
        near_dup["reliable"] = ratio <= UNRELIABLE_PARTNER_RATIO
        rows, cols = np.where(np.triu(matrix <= threshold, k=1))
        pairs = sorted(zip(rows.tolist(), cols.tolist(), strict=True), key=lambda ij: matrix[ij])
        if not near_dup["reliable"]:
            near_dup["closest_pairs"] = [
                {"a": entries[i]["path"], "b": entries[j]["path"],
                 "distance": round(float(matrix[i, j]), 5),
                 "crosses_partitions": entries[i]["partition"] != entries[j]["partition"]}
                for i, j in pairs[:20]]
            pairs = []  # güvenilmez ölçüyle binlerce sahte bulgu kaydedilmez
        for i, j in pairs:
            a, b = entries[i], entries[j]
            crosses = a["partition"] != b["partition"]
            for one, other in ((a, b), (b, a)):
                issues.append(_issue(
                    one["path"], one["partition"],
                    "split_conflict" if crosses else "near_duplicate",
                    "blocking" if crosses else "info",
                    "quarantined" if crosses else "flagged",
                    {"other": other["path"], "other_partition": other["partition"],
                     "distance": round(float(matrix[i, j]), 5), "threshold": threshold}))

    train = [e["quality"] for e in entries if e["partition"] == "train"]
    reference = {
        "images": len(train),
        "mean_brightness": round(float(np.mean([q["mean_brightness"] for q in train])), 3)
        if train else None,
        "laplacian_variance": round(float(np.mean([q["laplacian_variance"] for q in train])), 3)
        if train else None,
    }
    per_partition = Counter(e["partition"] for e in entries)
    blocking = sum(1 for i in issues if i["severity"] == "blocking")
    by_type = Counter(i["issue_type"] for i in issues)
    return {
        "category": category,
        "version": HEALTH_VERSION,
        "issues": sorted(issues, key=lambda i: (i["issue_type"], i["image_path"])),
        "summary": {
            "images_checked": len(entries) + by_type.get("decode_error", 0),
            "per_partition": dict(per_partition),
            "issue_counts": dict(sorted(by_type.items())),
            "blocking": blocking,
            "experiments_allowed": blocking == 0,
            "typical_size": list(typical) if typical else None,
            "reference": reference,
            "near_duplicate_calibration": calibration,
            "near_duplicate": near_dup,
        },
    }
