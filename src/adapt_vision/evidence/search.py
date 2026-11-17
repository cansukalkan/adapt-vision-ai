"""Kanıt Araştırmacısı'nın aracı: onaylı koleksiyonda getirme (RAG'in "R"si; LLM yok).

Koleksiyon yalnız lisansı doğrulanmış pasajlardan oluşur (``configs/evidence/sources.json``).
Arama eşik altında sonuç bulamazsa boş döner; kaynak uydurulmaz.

- ``EvidenceIndex``: BM25 (Sprint 5, ``bm25-v1``).
- ``HybridIndex`` (DEC-011 §4): BM25 + TF-IDF vektör benzerliği (kosinüs), ters sıra
  birleştirme (RRF, k = 60). Bir pasaj BM25 eşiğini ya da kosinüs eşiğini geçerse adaydır.
  Getirilen pasaj olduğu gibi gösterilir; metin üretilmez. Dizinin sürüm özeti
  (``index_version``) koleksiyon içeriğinden hesaplanır; önbellek bu sürüme bağlıdır.
"""

from __future__ import annotations

import hashlib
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
BM25_VERSION = "bm25-v1"
SEARCH_VERSION = "hybrid-bm25-tfidf-rrf-v1"
RRF_K = 60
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


class HybridIndex(EvidenceIndex):
    def __init__(self, passages: list[Passage], min_cosine: float = 0.15, **kwargs: Any):
        super().__init__(passages, **kwargs)
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.min_cosine = min_cosine
        self.vectorizer = TfidfVectorizer(tokenizer=tokenize, lowercase=False,
                                          token_pattern=None, sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([p.text for p in passages])
        payload = json.dumps([[p.passage_id, p.text] for p in passages], ensure_ascii=False)
        digest = hashlib.sha256(f"{SEARCH_VERSION}|{min_cosine}|{payload}".encode()).hexdigest()
        self.index_version = f"{SEARCH_VERSION}:{digest[:16]}"

    @classmethod
    def load(cls, path: Path = SOURCES_PATH) -> HybridIndex:
        base = EvidenceIndex.load(path)
        return cls(base.passages)

    def search(self, query: str, limit: int = 3, min_score: float = 2.0) -> list[dict[str, Any]]:
        bm25 = {r["passage_id"]: r for r in super().search(query, len(self.passages), 0.0)}
        cosine = (self.matrix @ self.vectorizer.transform([query]).T).toarray().ravel()
        by_id = {p.passage_id: i for i, p in enumerate(self.passages)}
        bm25_rank = {pid: r + 1 for r, pid in enumerate(
            sorted(bm25, key=lambda k: -bm25[k]["score"]))}
        vec_order = [self.passages[i].passage_id for i in cosine.argsort()[::-1]
                     if cosine[i] > 0]
        vec_rank = {pid: r + 1 for r, pid in enumerate(vec_order)}
        terms = set(tokenize(query))
        results = []
        for passage in self.passages:
            pid = passage.passage_id
            b = bm25.get(pid, {}).get("score", 0.0)
            c = float(cosine[by_id[pid]])
            if b < min_score and c < self.min_cosine:
                continue
            fused = sum(1 / (RRF_K + rank[pid]) for rank in (bm25_rank, vec_rank)
                        if pid in rank)
            doc = set(self.docs[by_id[pid]])
            results.append({"passage_id": pid, "source_id": passage.source_id,
                            "title": passage.title, "url": passage.url,
                            "location": passage.location, "text": passage.text,
                            "license": passage.license, "score": round(fused, 5),
                            "bm25": round(b, 3), "cosine": round(c, 4),
                            "matched_terms": sorted(terms & doc)})
        results.sort(key=lambda r: (-r["score"], r["passage_id"]))
        return results[:limit]


@lru_cache(maxsize=1)
def default_index() -> HybridIndex:
    return HybridIndex.load()
