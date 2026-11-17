"""Karma getirme (RAG) ve bağlam önbelleği (CAG), DEC-011 §4–5."""

from sqlalchemy import select

from adapt_vision.evidence.cache import ContextCache, cache_key, cache_summary
from adapt_vision.evidence.search import EvidenceIndex, HybridIndex, Passage, default_index
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import ContextCacheRow


def _passages():
    texts = ["memory bank of nominal patch features for anomaly detection",
             "lighting changes cause distribution shift in industrial images",
             "a recipe for baking bread with flour and water",
             "graph neural networks for molecules",
             "reinforcement learning for robots"]
    return [Passage(f"p{i}", "s", "t", "u", "özet", t, "CC0") for i, t in enumerate(texts)]


def test_hybrid_finds_paraphrase_that_bm25_threshold_misses():
    query = "nominal memory anomaly"
    bm25 = EvidenceIndex(_passages()).search(query, min_score=2.0)
    hybrid = HybridIndex(_passages()).search(query, min_score=2.0)
    assert [r["passage_id"] for r in hybrid][:1] == ["p0"]
    assert len(hybrid) >= len(bm25)
    top = hybrid[0]
    assert top["cosine"] > 0 and "memory" in top["matched_terms"]


def test_hybrid_returns_nothing_for_unrelated_query_and_version_tracks_content():
    index = HybridIndex(_passages())
    assert index.search("hydraulic pump vibration bearing") == []
    changed = _passages()
    changed[2] = Passage("p2", "s", "t", "u", "özet", "another text", "CC0")
    assert HybridIndex(changed).index_version != index.index_version


def test_real_collection_keeps_topic_rule_results():
    from adapt_vision.evidence.claims import CLAIM_QUERIES, TOPIC_TERMS

    index = default_index()
    blur = [r for r in index.search(CLAIM_QUERIES["blur"])
            if TOPIC_TERMS["blur"] & set(r["matched_terms"])]
    assert blur == []  # koleksiyonda bulanıklık pasajı yok: kaynak uydurulmaz
    assert index.search(CLAIM_QUERIES["method"])


def test_cache_memory_and_db_layers_return_identical_results(session_factory):
    calls = []
    index = HybridIndex(_passages())

    def search(query, limit=3):
        calls.append(query)
        return index.search(query, limit)

    first = ContextCache(search, index.index_version, session_factory)
    miss = first.search("lighting distribution shift")
    hit = first.search("lighting distribution shift")
    assert miss == hit and first.stats == {"memory_hits": 1, "db_hits": 0, "misses": 1}
    second = ContextCache(search, index.index_version, session_factory)  # yeni worker
    from_db = second.search("lighting distribution shift")
    assert from_db == miss and second.stats["db_hits"] == 1 and len(calls) == 1
    with session_scope(session_factory) as session:
        row = session.get(ContextCacheRow, cache_key(index.index_version,
                                                     "lighting distribution shift", 3))
        assert row.hits == 1
        assert cache_summary(session)["versions"][0]["entries"] >= 1


def test_new_index_version_does_not_reuse_old_entries(session_factory):
    index = HybridIndex(_passages())
    old = ContextCache(index.search, "eski-surum", session_factory)
    old.search("memory bank")
    new = ContextCache(index.search, index.index_version, session_factory)
    new.search("memory bank")
    assert new.stats["misses"] == 1
    with session_scope(session_factory) as session:
        versions = set(session.scalars(select(ContextCacheRow.index_version)))
    assert {"eski-surum", index.index_version} <= versions


def test_cached_result_cannot_be_mutated_by_caller():
    index = HybridIndex(_passages())
    cache = ContextCache(index.search, index.index_version)
    first = cache.search("memory bank")
    first[0]["text"] = "değiştirildi"
    assert cache.search("memory bank")[0]["text"] != "değiştirildi"
