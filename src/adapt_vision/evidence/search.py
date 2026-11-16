"""Kanıt Araştırmacısı'nın aracı: onaylı koleksiyonda BM25 araması (LLM yok).

Koleksiyon yalnız lisansı doğrulanmış pasajlardan oluşur (``configs/evidence/sources.json``).
Arama eşik altında sonuç bulamazsa boş döner; kaynak uydurulmaz.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from adapt_vision.config import PROJECT_ROOT

SOURCES_PATH = PROJECT_ROOT / "configs" / "evidence" / "sources.json"
SEARCH_VERSION = "bm25-v1"
STOPWORDS = frozenset("""a an and are as at be by for from has have in is it its of on or our
that the their this to we with which while when using use under than these those can also
both such into more not been between""".split())


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in words if w not in STOPWORDS]


@dataclass(frozen=True)
class Passage:
    passage_id: str
    source_id: str
    title: str
    url: str
    location: str
    text: str
    license: str


class EvidenceIndex:
    def __init__(self, passages: list[Passage], k1: float = 1.5, b: float = 0.75):
        self.passages = passages
        self.k1, self.b = k1, b
        self.docs = [tokenize(p.text) for p in passages]
        self.avg = sum(len(d) for d in self.docs) / max(len(self.docs), 1)
        frequency = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in frequency.items()}

    @classmethod
    def load(cls, path: Path = SOURCES_PATH) -> EvidenceIndex:
        data = json.loads(path.read_text(encoding="utf-8"))
        passages = [Passage(p["passage_id"], s["source_id"], s["title"], s["url"],
                            p["location"], p["text"], s["metadata_license"]["id"])
                    for s in data["sources"] for p in s["passages"]]
        return cls(passages)

    def search(self, query: str, limit: int = 3, min_score: float = 2.0) -> list[dict[str, Any]]:
        terms = tokenize(query)
        scored = []
        for passage, doc in zip(self.passages, self.docs, strict=True):
            counts = Counter(doc)
            score = 0.0
            for term in set(terms):
                tf = counts.get(term, 0)
                if tf:
                    norm = tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * len(doc)
                                                                  / self.avg))
                    score += self.idf.get(term, 0.0) * norm
            if score >= min_score:
                matched = sorted({t for t in terms if t in counts})
                scored.append({"passage_id": passage.passage_id, "source_id": passage.source_id,
                               "title": passage.title, "url": passage.url,
                               "location": passage.location, "text": passage.text,
                               "license": passage.license, "score": round(score, 3),
                               "matched_terms": matched})
        scored.sort(key=lambda r: -r["score"])
        return scored[:limit]


@lru_cache(maxsize=1)
def default_index() -> EvidenceIndex:
    return EvidenceIndex.load()
