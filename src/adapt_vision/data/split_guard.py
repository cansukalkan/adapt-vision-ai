"""Final test kapısı (needs FR-14, §20).

Araştırma tarafındaki kod (ajanlar, görsel model, API) bir dosyaya dokunmadan önce bu
kapıdan geçer. Final test bölmesindeki görüntüler ve onların maskeleri reddedilir
(``SPLIT_VIOLATION``). Split'te hiç bulunmayan ham dosyalar da reddedilir; böylece
"listede yok" bir dosya yoluyla kapı aşılamaz.

Final test görüntülerine yalnız ayrı değerlendirme süreci, proje dışındaki
``final_root`` klasöründen erişir (bkz. ``final_export``).
"""

from __future__ import annotations

from pathlib import Path

from adapt_vision.data.split_lock import LockedSplit
from adapt_vision.domain.errors import AppError, ErrorCode

RESEARCH_PARTITIONS = ("train", "dev_search", "dev_confirm")


def mask_to_image(relative: str) -> str:
    """``kat/ground_truth/kusur/001_mask.png`` → ``kat/test/kusur/001.png``."""
    parts = relative.split("/")
    if len(parts) == 4 and parts[1] == "ground_truth" and parts[3].endswith("_mask.png"):
        return f"{parts[0]}/test/{parts[2]}/{parts[3][: -len('_mask.png')]}.png"
    return relative


class SplitGuard:
    def __init__(self, split: LockedSplit, raw_root: Path):
        self.split = split
        self.raw_root = raw_root.resolve()

    def _relative(self, path: Path) -> str | None:
        resolved = path.resolve()
        if not resolved.is_relative_to(self.raw_root):
            return None
        return resolved.relative_to(self.raw_root).as_posix()

    def partition_of(self, path: Path) -> str | None:
        relative = self._relative(path)
        if relative is None:
            return None
        return self.split.partition_of(mask_to_image(relative))

    def assert_research_access(self, path: Path) -> str | None:
        """Ham veri dışındaki dosyalar (ör. demo/) kapının konusu değildir: ``None`` döner.

        Ham verideki dosya final testteyse veya split'te yoksa reddedilir.
        """
        relative = self._relative(path)
        if relative is None:
            return None
        partition = self.split.partition_of(mask_to_image(relative))
        if partition == "final_test":
            raise AppError(ErrorCode.SPLIT_VIOLATION,
                           "Final test görüntüsüne araştırma sürecinden erişilemez.", 403)
        if partition is None:
            raise AppError(ErrorCode.SPLIT_VIOLATION,
                           "Bu dosya kilitli split'te yok; araştırmada kullanılamaz.", 403)
        return partition

    def research_paths(self, category: str,
                       partitions: tuple[str, ...] = RESEARCH_PARTITIONS) -> list[Path]:
        allowed = tuple(p for p in partitions if p in RESEARCH_PARTITIONS)
        return [self.raw_root / p for p in self.split.paths(category, allowed)]
