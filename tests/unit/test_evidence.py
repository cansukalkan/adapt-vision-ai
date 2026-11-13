import pytest

from adapt_vision.domain.errors import SplitViolation
from adapt_vision.evidence.store import EvidenceStore, chunk_markdown
from adapt_vision.evidence.verify import verify_claim
from tests.fixtures.experiments import ROOT

LIGHT = ("# Aydınlatma\n\nAydınlatma kayması parlaklık ve kontrastı değiştirir. Flat-field "
         "düzeltmesi düşük frekanslı aydınlatma alanını böler.\n")
BLUR = ("# Keskinlik\n\nBulanıklık ve çözünürlük kaybı ince çizik kusurlarını gizler; "
        "giriş çözünürlüğünü artırmak yardımcı olabilir.\n")


def _store(tmp_path):
    (tmp_path / "light.md").write_text(LIGHT, encoding="utf-8")
    (tmp_path / "blur.md").write_text(BLUR, encoding="utf-8")
    store = EvidenceStore(tmp_path / "ev.sqlite")
    assert store.ingest(tmp_path / "light.md") == 1 and store.ingest(tmp_path / "blur.md") == 1
    return store


def test_chunks_keep_heading_locators():
    """ADR-011 §4: sürümlü bölütleme; pasaj kaynağı ve konumu taşır."""
    text = "# A\n\nbir\n\n## B\n\niki\n\n# C\n\nüç\n"
    assert chunk_markdown(text) == [("A", "bir"), ("A > B", "iki"), ("C", "üç")]


def test_ingest_is_idempotent_and_refuses_final_root(tmp_path):
    """needs §5.3: final test kökündeki dosya korpusa girmez; aynı pasaj tekrar eklenmez."""
    store = _store(tmp_path)
    assert store.ingest(tmp_path / "light.md") == 0 and len(store.passages()) == 2
    final = tmp_path / "final"
    final.mkdir()
    (final / "x.md").write_text("# gizli\n\nfinal\n", encoding="utf-8")
    with pytest.raises(SplitViolation):
        store.ingest(final / "x.md", forbidden=(final,))


def test_hybrid_search_ranks_the_relevant_passage_first(tmp_path):
    """FR-15: hibrit erişim (BM25 + TF-IDF, RRF)."""
    store = _store(tmp_path)
    top = store.search("aydınlatma kayması flat-field", k=2)
    assert top[0].passage.source == "light.md" and top[0].bm25_rank == 1
    assert store.search("çözünürlük çizik", k=1)[0].passage.source == "blur.md"
    assert store.search("???", k=3) == []


def test_claim_verification_statuses(tmp_path):
    """FR-16: desteklenmeyen iddia ayrılır; kanıtsız iddia çekimserliğe gider."""
    store = _store(tmp_path)
    pid = store.search("aydınlatma", k=1)[0].passage.passage_id
    ok = verify_claim("h1", "Aydınlatma kayması parlaklığı değiştirir", [pid], store)
    assert ok.status == "supported" and ok.overlap >= 0.2
    off = verify_claim("h2", "Komşu sayısı bellek bankasını küçültür", [pid], store)
    assert off.status == "unsupported"
    assert verify_claim("h3", "x", [], store).status == "no_evidence"
    assert verify_claim("h4", "aydınlatma", ["psg_yok"], store).status == "unsupported"


def test_real_corpus_finds_the_policy_protocol(tmp_path):
    store = EvidenceStore(tmp_path / "ev.sqlite")
    for doc in ("docs/protocol.md", "docs/decisions/DEC-004-policy-run-protocol.md"):
        store.ingest(ROOT / doc, source=doc)
    hits = store.search("göreli drift kalite sinyali temiz", k=3)
    assert any("DEC-004" in h.passage.source for h in hits)
