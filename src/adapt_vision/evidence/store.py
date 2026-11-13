"""Kanıt koleksiyonu ve hibrit erişim (needs §10 Evidence Research, FR-15; ADR-011 §4; PB-28).

Onaylı belgeler (protokol, veri kartı, karar kayıtları) başlık bazında pasajlara bölünür ve
SQLite'ta saklanır. Erişim hibrittir: FTS5 BM25 ile TF-IDF kosinüs benzerliği, reciprocal rank
fusion (k=60) ile birleştirilir. Korpus küçük ve Türkçe olduğundan yoğun anlamsal gömme yerine
TF-IDF kullanılır; ek bağımlılık gerekmez (ADR-011 S5A notu). Pasaj kimliği içerik hash'idir;
alım idempotenttir. Pasajlar veri olarak işlenir, talimat değildir (needs §20). Final test kökü
altındaki dosyalar alınmaz (needs §5.3).
"""

from __future__ import annotations

import math
import re
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path

from pydantic import Field

from adapt_vision.domain.base import DomainModel, Identifier, Sha256
from adapt_vision.domain.errors import SplitViolation
from adapt_vision.storage.hashing import sha256_bytes

TOKEN = re.compile(r"\w{2,}", re.UNICODE)
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
RRF_K = 60


def tokens(text: str) -> list[str]:
    return [t.lower() for t in TOKEN.findall(text)]


def chunk_markdown(text: str, *, max_chars: int = 800) -> list[tuple[str, str]]:
    heads: list[str] = []
    out: list[tuple[str, str]] = []
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            out.append((" > ".join(heads) or "(giriş)", body))
        buf.clear()

    for line in text.splitlines():
        match = HEADING.match(line)
        if match:
            flush()
            level = len(match.group(1))
            heads[:] = [*heads[:level - 1], match.group(2).strip()]
            continue
        if not line.strip() and sum(len(b) for b in buf) >= max_chars:
            flush()
            continue
        buf.append(line)
    flush()
    return out


class Passage(DomainModel):
    passage_id: Identifier
    source: str
    locator: str
    text: str = Field(min_length=1)
    sha256: Sha256


class Retrieved(DomainModel):
    passage: Passage
    score: float
    bm25_rank: int | None = None
    dense_rank: int | None = None


class EvidenceStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.executescript(
            "CREATE TABLE IF NOT EXISTS passages (id TEXT PRIMARY KEY, source TEXT NOT NULL, "
            "locator TEXT NOT NULL, text TEXT NOT NULL, sha256 TEXT NOT NULL);"
            "CREATE VIRTUAL TABLE IF NOT EXISTS passages_fts USING fts5(id UNINDEXED, text);")

    def close(self) -> None:
        self._db.close()

    def ingest(self, doc: Path, *, source: str | None = None,
               forbidden: Sequence[Path] = ()) -> int:
        resolved = doc.resolve()
        for root in forbidden:
            if resolved.is_relative_to(root.resolve()):
                raise SplitViolation("final test kökündeki belge kanıt korpusuna giremez",
                                     {"path": doc.name})
        added = 0
        with self._db:
            for locator, body in chunk_markdown(doc.read_text(encoding="utf-8")):
                sha = sha256_bytes(body.encode("utf-8"))
                pid = f"psg_{sha[:16]}"
                cur = self._db.execute("INSERT OR IGNORE INTO passages VALUES (?, ?, ?, ?, ?)",
                                       (pid, source or doc.name, locator, body, sha))
                if cur.rowcount:
                    self._db.execute("INSERT INTO passages_fts (id, text) VALUES (?, ?)",
                                     (pid, body))
                    added += 1
        return added

    def _rows(self, sql: str, params: Sequence[object] = ()) -> list[Passage]:
        return [Passage(passage_id=r[0], source=r[1], locator=r[2], text=r[3], sha256=r[4])
                for r in self._db.execute(sql, params).fetchall()]

    def passages(self) -> list[Passage]:
        return self._rows("SELECT id, source, locator, text, sha256 FROM passages ORDER BY id")

    def get(self, ids: Sequence[str]) -> list[Passage]:
        if not ids:
            return []
        marks = ",".join("?" * len(ids))
        found = {p.passage_id: p for p in self._rows(
            f"SELECT id, source, locator, text, sha256 FROM passages WHERE id IN ({marks})",
            list(ids))}
        return [found[i] for i in ids if i in found]

    def _bm25(self, query: str, k: int) -> list[str]:
        terms = sorted(set(tokens(query)))
        if not terms:
            return []
        match = " OR ".join(f'"{t}"' for t in terms)
        rows = self._db.execute("SELECT id FROM passages_fts WHERE passages_fts MATCH ? "
                                "ORDER BY bm25(passages_fts) LIMIT ?", (match, k)).fetchall()
        return [r[0] for r in rows]

    def _dense(self, query: str, k: int) -> list[str]:
        items = self.passages()
        docs = [Counter(tokens(p.text)) for p in items]
        df = Counter(t for d in docs for t in d)
        idf = {t: math.log((1 + len(docs)) / (1 + c)) + 1.0 for t, c in df.items()}

        def unit(counts: Counter[str]) -> dict[str, float]:
            vec = {t: f * idf.get(t, 0.0) for t, f in counts.items()}
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            return {t: v / norm for t, v in vec.items()}

        q = unit(Counter(tokens(query)))
        scored = [(sum(q.get(t, 0.0) * w for t, w in unit(d).items()), p.passage_id)
                  for d, p in zip(docs, items, strict=True)]
        ranked = sorted((s for s in scored if s[0] > 0), key=lambda s: (-s[0], s[1]))
        return [pid for _, pid in ranked[:k]]

    def search(self, query: str, k: int = 5) -> list[Retrieved]:
        bm25, dense = self._bm25(query, 4 * k), self._dense(query, 4 * k)
        score: dict[str, float] = defaultdict(float)
        for ranking in (bm25, dense):
            for rank, pid in enumerate(ranking, start=1):
                score[pid] += 1.0 / (RRF_K + rank)
        top = sorted(score, key=lambda p: (-score[p], p))[:k]
        by_id = {p.passage_id: p for p in self.get(top)}
        return [Retrieved(passage=by_id[p], score=score[p],
                          bm25_rank=bm25.index(p) + 1 if p in bm25 else None,
                          dense_rank=dense.index(p) + 1 if p in dense else None) for p in top]
