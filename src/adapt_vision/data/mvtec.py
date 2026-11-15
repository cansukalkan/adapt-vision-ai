"""MVTec AD klasör tarayıcısı.

Beklenen yapı::

    <kategori>/train/good/*.png              normal eğitim görüntüleri
    <kategori>/test/<kusur|good>/*.png       resmi test görüntüleri
    <kategori>/ground_truth/<kusur>/<ad>_mask.png   kusur maskeleri
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

IMAGE_SUFFIX = ".png"


@dataclass(frozen=True, order=True)
class MvtecRecord:
    image_path: str  # veri köküne göre POSIX yolu; sıralama anahtarı
    category: str
    official_split: Literal["train", "test"]
    defect_type: str  # "good" ya da kusur klasörünün adı
    mask_path: str | None
    is_anomaly: bool


def scan_mvtec(root: Path) -> list[MvtecRecord]:
    records: list[MvtecRecord] = []
    for category_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        category = category_dir.name
        for split in ("train", "test"):
            split_dir = category_dir / split
            if not split_dir.is_dir():
                continue
            for defect_dir in sorted(p for p in split_dir.iterdir() if p.is_dir()):
                defect = defect_dir.name
                for image in sorted(defect_dir.glob(f"*{IMAGE_SUFFIX}")):
                    mask_rel = None
                    if defect != "good":
                        mask = category_dir / "ground_truth" / defect / f"{image.stem}_mask.png"
                        if mask.is_file():
                            mask_rel = mask.relative_to(root).as_posix()
                    records.append(
                        MvtecRecord(
                            image_path=image.relative_to(root).as_posix(),
                            category=category,
                            official_split=split,  # type: ignore[arg-type]
                            defect_type=defect,
                            mask_path=mask_rel,
                            is_anomaly=defect != "good",
                        )
                    )
    return sorted(records)
