"""Final test erişim kapısı (FR-14, needs §5.3, §12.4).

Araştırma sürecindeki her veri okuma bu kapıdan geçer. Final test örnekleri,
etiketleri ve hatta üyelik bilgisi yalnız evaluator profiline açıktır.
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum

from adapt_vision.domain.data import SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import SplitViolation


class AccessProfile(StrEnum):
    RESEARCH = "research"
    EVALUATOR = "evaluator"


class SplitGuard:
    def __init__(self, split_version: SplitVersion, profile: AccessProfile) -> None:
        self._split_version = split_version
        self._profile = profile

    @property
    def profile(self) -> AccessProfile:
        return self._profile

    def check(self, split: Split | str) -> None:
        if Split(split) is Split.FINAL_TEST and self._profile is not AccessProfile.EVALUATOR:
            raise SplitViolation(
                "final_test yalnız evaluator profiline açık",
                {"profile": self._profile.value, "split_version": self._split_version.id},
            )

    def assets_for(self, split: Split) -> tuple[str, ...]:
        self.check(split)
        return self._split_version.assets_in(Split(split))

    def split_of(self, asset_id: str) -> Split:
        try:
            split = self._split_version.split_of(asset_id)
        except KeyError as exc:
            raise SplitViolation(
                "varlık bu split görünümünde yok (final_test olabilir)",
                {"asset_id": asset_id, "split_version": self._split_version.id},
            ) from exc
        self.check(split)
        return split

    def require_allowed(self, asset_ids: Iterable[str]) -> None:
        for asset_id in asset_ids:
            self.split_of(asset_id)
