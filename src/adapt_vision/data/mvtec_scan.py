"""MVTec AD dizin tarayıcısı: kategori ve kusur kapsamı raporu (needs §5.1, §12.2).

Kategori seçimi sonuç görülmeden, yalnız örnek ve maske yeterliliğiyle yapılır.
Ontoloji eşleşmesi anahtar kelime ADAYIDIR; semantik etiket doğrulaması değildir.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from PIL import Image
from pydantic import NonNegativeInt

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.enums import DefectLabel

IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"})
ONTOLOGY_KEYWORDS: tuple[tuple[str, DefectLabel], ...] = (
    ("crack", DefectLabel.CRACK),
    ("scratch", DefectLabel.SCRATCH),
    ("bent", DefectLabel.DEFORMATION),
    ("squeeze", DefectLabel.DEFORMATION),
    ("fold", DefectLabel.DEFORMATION),
    ("rust", DefectLabel.CORROSION),
    ("corros", DefectLabel.CORROSION),
    ("oxid", DefectLabel.CORROSION),
)


class DefectTypeStats(DomainModel):
    name: str
    n_images: NonNegativeInt
    n_masks: NonNegativeInt
    ontology_candidate: DefectLabel


class CategoryStats(DomainModel):
    category: str
    n_train_good: NonNegativeInt
    n_test_good: NonNegativeInt
    defect_types: tuple[DefectTypeStats, ...]
    image_size: tuple[int, int] | None

    @property
    def n_test_anomalous(self) -> int:
        return sum(d.n_images for d in self.defect_types)

    @property
    def mask_coverage(self) -> float:
        total = self.n_test_anomalous
        return sum(d.n_masks for d in self.defect_types) / total if total else 0.0


def suggest_ontology(defect_name: str) -> DefectLabel:
    lowered = defect_name.lower()
    for keyword, label in ONTOLOGY_KEYWORDS:
        if keyword in lowered:
            return label
    return DefectLabel.UNKNOWN_ANOMALY


def _images(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)


def scan_category(cat_dir: Path) -> CategoryStats:
    train_good = _images(cat_dir / "train" / "good")
    test_dir = cat_dir / "test"
    test_good = _images(test_dir / "good")
    defect_dirs = (
        sorted(p for p in test_dir.iterdir() if p.is_dir() and p.name != "good")
        if test_dir.is_dir()
        else []
    )
    defects = []
    for sub in defect_dirs:
        images = _images(sub)
        mask_stems = {m.stem for m in _images(cat_dir / "ground_truth" / sub.name)}
        n_masks = sum(1 for img in images if f"{img.stem}_mask" in mask_stems)
        defects.append(
            DefectTypeStats(
                name=sub.name,
                n_images=len(images),
                n_masks=n_masks,
                ontology_candidate=suggest_ontology(sub.name),
            )
        )
    sample = (train_good or test_good)[:1]
    image_size = None
    if sample:
        with Image.open(sample[0]) as img:
            image_size = img.size
    return CategoryStats(
        category=cat_dir.name,
        n_train_good=len(train_good),
        n_test_good=len(test_good),
        defect_types=tuple(defects),
        image_size=image_size,
    )


def scan_mvtec(root: Path) -> list[CategoryStats]:
    if not root.is_dir():
        raise FileNotFoundError(f"veri kökü bulunamadı: {root}")
    categories = sorted(p for p in root.iterdir() if (p / "train").is_dir())
    if not categories:
        raise FileNotFoundError(f"{root} altında 'train/' içeren kategori yok")
    return [scan_category(c) for c in categories]


def coverage_table(stats: list[CategoryStats]) -> pd.DataFrame:
    rows = []
    for s in stats:
        candidates = sorted(
            {d.ontology_candidate.value for d in s.defect_types}
            - {DefectLabel.UNKNOWN_ANOMALY.value}
        )
        rows.append(
            {
                "category": s.category,
                "n_train_good": s.n_train_good,
                "n_test_good": s.n_test_good,
                "n_test_anomalous": s.n_test_anomalous,
                "n_defect_types": len(s.defect_types),
                "mask_coverage": round(s.mask_coverage, 3),
                "image_w": s.image_size[0] if s.image_size else None,
                "image_h": s.image_size[1] if s.image_size else None,
                "ontology_candidates": ",".join(candidates),
                "defect_types": ",".join(d.name for d in s.defect_types),
            }
        )
    return pd.DataFrame(rows)


def coverage_markdown(stats: list[CategoryStats]) -> str:
    table = coverage_table(stats)
    header = "| " + " | ".join(table.columns) + " |"
    divider = "|" + "---|" * len(table.columns)
    body = [
        "| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |"
        for row in table.itertuples(index=False)
    ]
    note = (
        "\n> `ontology_candidates` anahtar kelime eşleşmesidir ve doğrulanmamış adaydır; "
        "semantik kusur iddiası için uzman/etiket doğrulaması gerekir (needs §5.1).\n"
    )
    return "\n".join([header, divider, *body]) + "\n" + note
