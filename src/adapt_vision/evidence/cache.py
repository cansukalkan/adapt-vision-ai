"""Bağlam önbelleği (CAG, DEC-011 §5).

Sık kullanılan kanıt sorgularının sonuçları iki katmanda tutulur:

1. **Süreç içi LRU** (en fazla ``capacity`` kayıt): aynı worker'da tekrar eden sorgu anında döner.
2. **Veri tabanı** (``context_cache`` tablosu): worker yeniden başlasa ya da başka bir worker
   çalışsa da önceden getirilmiş bağlam yeniden hesaplanmaz.

Anahtar = SHA-256(dizin sürümü | sorgu | sınır). Koleksiyon değişince dizin sürümü, dolayısıyla
anahtar değişir; eski kayıt kullanılmaz. Önbellek sonucu değiştirmez: isabette dönen liste,
ıskada hesaplanan listeyle birebir aynıdır (testli).
"""

from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from adapt_vision.storage.models import ContextCacheRow

Search = Callable[..., list[dict[str, Any]]]


def cache_key(index_version: str, query: str, limit: int) -> str:
    return hashlib.sha256(f"{index_version}|{query}|{limit}".encode()).hexdigest()


class ContextCache:
    def __init__(self, search: Search, index_version: str, session_factory=None,
                 capacity: int = 256):
        self._search = search
        self.index_version = index_version
        self.factory = session_factory
        self.capacity = capacity
        self._memory: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
        self.stats = {"memory_hits": 0, "db_hits": 0, "misses": 0}

    def _remember(self, key: str, results: list[dict[str, Any]]) -> None:
        self._memory[key] = results
        self._memory.move_to_end(key)
        while len(self._memory) > self.capacity:
            self._memory.popitem(last=False)

    def search(self, query: str, limit: int = 3) -> list[dict[str, Any]]:
        key = cache_key(self.index_version, query, limit)
        if key in self._memory:
            self.stats["memory_hits"] += 1
            self._memory.move_to_end(key)
            return json.loads(json.dumps(self._memory[key]))  # çağıran değiştiremesin
        if self.factory is not None:
            from adapt_vision.storage.db import session_scope

            with session_scope(self.factory) as session:
                row = session.get(ContextCacheRow, key)
                if row is not None:
                    row.hits += 1
                    row.last_hit_at = func.clock_timestamp()
                    results = list(row.results)
                    self.stats["db_hits"] += 1
                    self._remember(key, results)
                    return json.loads(json.dumps(results))
        results = self._search(query, limit)
        self.stats["misses"] += 1
        self._remember(key, results)
        if self.factory is not None:
            from adapt_vision.storage.db import session_scope

            with session_scope(self.factory) as session:
                session.execute(insert(ContextCacheRow).values(
                    cache_key=key, index_version=self.index_version, query=query,
                    results=results).on_conflict_do_nothing(index_elements=["cache_key"]))
        return json.loads(json.dumps(results))


def cache_summary(session) -> dict[str, Any]:
    rows = session.execute(select(ContextCacheRow.index_version, func.count(),
                                  func.coalesce(func.sum(ContextCacheRow.hits), 0))
                           .group_by(ContextCacheRow.index_version)).all()
    return {"versions": [{"index_version": v, "entries": n, "db_hits": int(h)}
                         for v, n, h in rows]}
