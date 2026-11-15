"""Hedef kusur türleri (çatlak, korozyon, deformasyon) için veri kapsam matrisi.

needs §5.1: Üç hedef türün tamamının yeterli etiketle bulunduğu varsayılmaz.
Matris, hangi türde ne kadar görüntü ve maske olduğunu açıkça gösterir.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from adapt_vision.config import PROJECT_ROOT
from adapt_vision.data.mvtec import MvtecRecord

DEFAULT_MAPPING_PATH = PROJECT_ROOT / "configs" / "datasets" / "mvtec_target_mapping.json"
TARGET_ORDER = ("crack", "corrosion", "deformation", "other")


@dataclass(frozen=True)
class CoverageRow:
    target: str
    category: str
    defect_type: str
    images: int
    masks: int


def load_mapping(path: Path = DEFAULT_MAPPING_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _target_of(defect_type: str, mapping: dict[str, Any]) -> str:
    for target, spec in mapping["targets"].items():
        if defect_type in spec["defect_types"]:
            return target
    return "other"


def coverage_matrix(records: list[MvtecRecord], mapping: dict[str, Any]) -> list[CoverageRow]:
    images: Counter[tuple[str, str]] = Counter()
    masks: Counter[tuple[str, str]] = Counter()
    for record in records:
        if not record.is_anomaly:
            continue
        key = (record.category, record.defect_type)
        images[key] += 1
        if record.mask_path:
            masks[key] += 1
    rows = [
        CoverageRow(_target_of(defect, mapping), category, defect, images[(category, defect)],
                    masks[(category, defect)])
        for category, defect in images
    ]
    return sorted(rows, key=lambda r: (TARGET_ORDER.index(r.target), r.category, r.defect_type))


def render_coverage_markdown(rows: list[CoverageRow], mapping: dict[str, Any]) -> str:
    lines = [
        "# Veri Kapsam Matrisi — MVTec AD",
        "",
        "Bu tablo, tezde adı geçen üç hedef kusur türü (çatlak, korozyon, deformasyon) için "
        "veri setinde kaç kusurlu görüntü ve kaç **maske** (kusurun yerini gösteren siyah-beyaz "
        "görüntü) bulunduğunu gösterir.",
        "",
        f"> Eşleme: `{mapping.get('mapping_id', '-')}`. {mapping.get('note', '')}",
        "",
        "## Özet",
        "",
        "| Hedef | Kusurlu görüntü | Maske | Kategori sayısı | Durum |",
        "|---|---:|---:|---:|---|",
    ]
    labels = {t: s.get("label_tr", t) for t, s in mapping["targets"].items()}
    labels.setdefault("other", "Diğer anomali")
    for target in TARGET_ORDER:
        subset = [r for r in rows if r.target == target]
        if not subset:
            reason = mapping["targets"].get(target, {}).get("why_empty", "")
            lines.append(f"| {labels.get(target, target)} | 0 | 0 | 0 | **veri yok**. {reason} |")
            continue
        n_img = sum(r.images for r in subset)
        n_mask = sum(r.masks for r in subset)
        n_cat = len({r.category for r in subset})
        lines.append(f"| {labels.get(target, target)} | {n_img} | {n_mask} | {n_cat} | var |")
    lines += [
        "",
        "## Ayrıntı",
        "",
        "| Hedef | Kategori | MVTec kusur türü | Görüntü | Maske |",
        "|---|---|---|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {labels.get(r.target, r.target)} | {r.category} | `{r.defect_type}` | "
            f"{r.images} | {r.masks} |"
        )
    lines += [
        "",
        "## Ne anlama geliyor?",
        "",
        "- **Korozyon** için veri yoktur. Sistem bir görüntüye \"korozyon\" demez; "
        "en fazla `unknown_anomaly` (türü bilinmeyen anomali) der (needs §2.1, §5.1).",
        "- Çatlak ve deformasyon türleri klasör adlarına göre eşlenmiştir. Bu eşleme uzman "
        "tarafından doğrulanmamıştır.",
        "- Tezin ölçülen ana görevi **genel anomali tespiti ve lokalizasyonudur**. Kusur türü "
        "sınıflandırması ana sonuç değildir.",
        "",
    ]
    return "\n".join(lines)
