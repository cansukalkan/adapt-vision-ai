"""Split kilidi (needs §5.3, §12.4).

Taslak split (``split_draft_v0``) bir kez kilitlenir ve ``split_v1`` olur. Kilitli dosyanın
içerik özeti (SHA-256) dosyanın içine yazılır. Yükleme sırasında özet yeniden hesaplanır;
sonradan elle yapılan bir değişiklik (ör. bir final test görüntüsünü geliştirmeye kaydırmak)
fark edilir ve dosya kullanılmaz.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.files import write_json_atomic

LOCKED_SPLIT_ID = "split_v1"
PARTITIONS = ("train", "dev_search", "dev_confirm", "final_test")


def _content_hash(assignments: list[dict[str, Any]]) -> str:
    canonical = json.dumps(sorted(assignments, key=lambda a: a["image_path"]),
                           sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class LockedSplit:
    split_id: str
    status: str
    primary_category: str
    secondary_categories: tuple[str, ...]
    assignments_hash: str
    by_path: dict[str, dict[str, Any]]

    def partition_of(self, image_path: str) -> str | None:
        entry = self.by_path.get(image_path)
        return entry["split"] if entry else None

    def paths(self, category: str, partitions: tuple[str, ...]) -> list[str]:
        return sorted(p for p, a in self.by_path.items()
                      if a["category"] == category and a["split"] in partitions)


def lock_split(draft_path: Path, out_path: Path, decision_id: str, primary_category: str,
               secondary_categories: tuple[str, ...] = ()) -> dict[str, Any]:
    if out_path.exists():
        raise AppError(ErrorCode.INVALID_SCHEMA,
                       f"{out_path.name} zaten kilitli; kilitli split üzerine yazılmaz.", 409)
    draft = json.loads(draft_path.read_text(encoding="utf-8"))
    if draft.get("status") != "draft":
        raise AppError(ErrorCode.INVALID_SCHEMA, "Yalnız taslak split kilitlenebilir.", 400)
    assignments = draft["assignments"]
    categories = {a["category"] for a in assignments}
    for category in (primary_category, *secondary_categories):
        if category not in categories:
            raise AppError(ErrorCode.INVALID_SCHEMA, f"Split'te olmayan kategori: {category}", 400)
    locked = {
        **{k: v for k, v in draft.items() if k != "assignments"},
        "split_id": LOCKED_SPLIT_ID,
        "status": "locked",
        "locked_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "locked_from": draft.get("split_id"),
        "decision_id": decision_id,
        "primary_category": primary_category,
        "secondary_categories": list(secondary_categories),
        "assignments_sha256": _content_hash(assignments),
        "assignments": assignments,
    }
    write_json_atomic(locked, out_path)
    return locked


def load_locked_split(path: Path) -> LockedSplit:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("status") != "locked":
        raise AppError(ErrorCode.INVALID_SCHEMA, f"{path.name} kilitli bir split değil.", 400)
    actual = _content_hash(data["assignments"])
    if actual != data.get("assignments_sha256"):
        raise AppError(ErrorCode.ARTIFACT_MISMATCH,
                       "Kilitli split dosyası değiştirilmiş (özet uyuşmuyor); kullanılmaz.", 409)
    return LockedSplit(
        split_id=data["split_id"], status=data["status"],
        primary_category=data["primary_category"],
        secondary_categories=tuple(data.get("secondary_categories", [])),
        assignments_hash=actual,
        by_path={a["image_path"]: a for a in data["assignments"]},
    )
