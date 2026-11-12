"""Aday yapılandırmalar (DEC-004 §3): incumbent'a tek bir D/M eylemi eklenir.

Bir yapılandırma, başlangıçtan farkını oluşturan eylem kümesiyle (katalog sırasında) tanımlanır.
Aynı yapılandırma anahtarını değiştiren eski eylem yenisiyle yer değiştirir. Koşuda daha önce
değerlendirilmiş yapılandırmalar aday değildir; kural bütün politikalar için aynıdır.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from adapt_vision.domain.actions import ActionCatalog, ActionSpec
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.execution.catalog import ExperimentConfig, applicable, apply_action

FIT_FAMILIES = (ActionFamily.DATA, ActionFamily.MODEL)


@dataclass(frozen=True)
class Candidate:
    action: str
    action_ids: tuple[str, ...]
    config: ExperimentConfig


def configurable(catalog: ActionCatalog, family: ModelFamily,
                 families: Sequence[ActionFamily] = FIT_FAMILIES) -> list[ActionSpec]:
    return [a for a in catalog.actions if a.family in families and applicable(a, family)]


def ordered(ids: Collection[str], catalog: ActionCatalog) -> tuple[str, ...]:
    position = {a.id: i for i, a in enumerate(catalog.actions)}
    return tuple(sorted(set(ids), key=position.__getitem__))


def with_action(ids: Sequence[str], action: str, catalog: ActionCatalog) -> tuple[str, ...]:
    keys = set(catalog.get(action).changes)
    kept = [i for i in ids if not keys & set(catalog.get(i).changes)]
    return ordered([*kept, action], catalog)


def compose(initial: ExperimentConfig, ids: Sequence[str],
            catalog: ActionCatalog) -> ExperimentConfig:
    seen: set[str] = set()
    config = initial
    for action_id in ordered(ids, catalog):
        action = catalog.get(action_id)
        if seen & set(action.changes):
            raise ValueError(f"aynı yapılandırma anahtarını değiştiren eylemler: {list(ids)}")
        seen |= set(action.changes)
        config = apply_action(config, action)
    return config


def neighbors(initial: ExperimentConfig, incumbent_ids: Sequence[str], catalog: ActionCatalog,
              evaluated: Collection[str]) -> list[Candidate]:
    out: list[Candidate] = []
    seen: set[str] = set()
    for action in configurable(catalog, initial.family):
        if action.id in incumbent_ids:
            continue
        ids = with_action(incumbent_ids, action.id, catalog)
        config = compose(initial, ids, catalog)
        key = config.key()
        if key in evaluated or key in seen:
            continue
        seen.add(key)
        out.append(Candidate(action.id, ids, config))
    return out
