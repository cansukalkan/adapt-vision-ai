"""Final test görüntülerini ayrı değerlendirme alanına kopyalar (needs §5.3, §19.2).

Hedef klasör proje klasörünün **dışında** olmalıdır; ajanların ve geliştirme kodunun
çalıştığı köke bağlanmaz. Kopyalar bayt bayt aynıdır ve bir manifestle doğrulanabilir.
Ham veri (``data/raw``) değiştirilmez.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from adapt_vision.data.manifest import build_manifest, write_manifest
from adapt_vision.data.split_lock import LockedSplit
from adapt_vision.domain.errors import AppError, ErrorCode


def _mask_for(image_relative: str) -> str | None:
    parts = image_relative.split("/")
    if len(parts) == 4 and parts[1] == "test" and parts[2] != "good":
        stem = parts[3][: -len(".png")]
        return f"{parts[0]}/ground_truth/{parts[2]}/{stem}_mask.png"
    return None


def export_final_test(split: LockedSplit, raw_root: Path, final_root: Path,
                      project_root: Path, dataset: str = "mvtec_ad") -> dict[str, Any]:
    target = final_root.resolve()
    if target.is_relative_to(project_root.resolve()):
        raise AppError(ErrorCode.SPLIT_VIOLATION,
                       "Final test alanı proje klasörünün içinde olamaz.", 400)
    out = target / dataset
    for image, entry in sorted(split.by_path.items()):
        if entry["split"] != "final_test":
            continue
        for relative in (image, _mask_for(image)):
            if relative is None or not (raw_root / relative).is_file():
                continue
            destination = out / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(raw_root / relative, destination)
    manifest = build_manifest(out, f"{dataset}_final_test", None)
    manifest["split_id"] = split.split_id
    manifest["assignments_sha256"] = split.assignments_hash
    write_manifest(manifest, target / "final_manifest.json")
    return manifest
