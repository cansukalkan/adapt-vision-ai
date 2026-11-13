# Sprint 5A — Güvenlik, Kanıt, Judge ve CAG Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Protokol dondurmasından önce ajan döngüsünü tamamlamak:
- imzalı mesajlar ve kısa ömürlü yetki tokenları (PB-49);
- onaylı belgelerden kanıt koleksiyonu, hibrit erişim ve iddia–kanıt doğrulaması (PB-28);
- iki aşamalı Judge kapısı (PB-50);
- CAG'nin sanal maliyet adaleti (PB-51).

**Architecture:**
- **Güvenlik:** `agents/security.py` sağlar: Ed25519 anahtar deposu, zarf imzası, EdDSA JWT yetki tokenı, imzalı onay. Araç geçidi tokenı her çağrıda doğrular.
- **Kanıt:** `evidence/store.py` belgeleri SQLite FTS5 + TF-IDF ile saklar ve arar (RRF füzyonu). `evidence/verify.py` sözcüksel iddia–kanıt denetimi yapar.
- **Judge:** `agents/judge.py` önce deterministik denetimleri, sonra rubrikli LLM değerlendirmesini çalıştırır; kural fallback'i vardır.
- **Supervisor:** Evidence Research rolünü, her döngüde açık Judge kapısını ve isteğe bağlı güvenlik bağlamını yönetir.

**Tech Stack:** Python 3.12, `cryptography` (Ed25519), `PyJWT` (EdDSA), `sqlite3` FTS5, Pydantic 2, pytest, ruff (≤ 100).

**Spec:**
- [ADR-011](../../decisions/ADR-011-agent-infrastructure.md) §4, §5, §7, §10
- [ADR-012](../../decisions/ADR-012-local-open-weight-llm.md)
- needs §10, §11.4, §20, §21; FR-15/16

## Global Constraints

- Her komuttan önce: `export UV_PROJECT_ENVIRONMENT="C:/Users/cansu/.venvs/adapt-vision" VIRTUAL_ENV=`.
- Özel anahtarlar repo dışında, `--keys-dir` altında tutulur; hiçbir loga, karta veya mesaja girmez (NFR-09).
- Kanıt korpusu yalnız onaylı belgelerdir. Final test kökü altındaki dosyalar alınmaz (`SplitViolation`). Pasajlar veri olarak işlenir, talimat değildir (needs §20).
- Judge hiçbir kapıyı geçersiz kılamaz. Deterministik denetimde başarısız olan çıktı LLM'e gitmeden `revise` alır (ADR-011 §10).
- Önbellekten veya replay'den gelen LLM yanıtında da sanal token maliyeti düşülür (needs §11.4).
- Kod blokları `<!-- file: yol -->` ardından tam içeriktir. Var olan dosyalardaki değişiklikler yerleriyle birlikte verilir.

---

### Task 1: Kimlik, imza ve yetki tokenı

**Files:**
- Create: `src/adapt_vision/agents/security.py`
- Modify:
  - `src/adapt_vision/domain/agents.py`: `ToolCall`'a `capability_token: str | None = None`.
  - `src/adapt_vision/agents/tools.py`: `ToolGateway(..., token_verifier=None)`; izin denetiminden sonra `token_verifier.check(...)`.
  - `schemas/tool_call.schema.json`: betikle.
- Test: `tests/unit/test_security.py`

**Interfaces:**
- Produces:
  - `KeyStore(root)` ve metotları: `.private_key(agent_id)`, `.card(card) -> AgentCard`
  - `public_key_text(key)`
  - `sign_envelope(env, key)`, `verify_envelope(env, card) -> bool`, `envelope_verifier(registry)`
  - `issue_token(key, *, issuer, subject, tools, case_id, now, ttl=TOKEN_TTL) -> tuple[str, CapabilityToken]`
  - `TokenVerifier(issuer_public, *, issuer)` ve metodu: `.check(token, *, tool, subject)`
  - `sign_approval(payload, key, *, signer) -> dict`, `verify_approval(record, *, expected_public) -> bool`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_security.py -->
```python
from datetime import UTC, datetime, timedelta

import pytest

from adapt_vision.agents.bus import AgentRegistry, MessageBus, envelope
from adapt_vision.agents.roles import make_card
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.security import (
    KeyStore,
    TokenVerifier,
    envelope_verifier,
    issue_token,
    public_key_text,
    sign_approval,
    sign_envelope,
    verify_approval,
    verify_envelope,
)
from adapt_vision.agents.tools import ToolGateway, ToolRegistry, ToolSpec
from adapt_vision.domain.agents import ToolCall
from adapt_vision.domain.errors import AdaptError, ErrorCode
from tests.fixtures.experiments import ROOT
from tests.unit.test_tools import Args, Out

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
NOW = datetime.now(UTC)


def _cards(ks):
    return (ks.card(make_card("supervisor", ("orchestrate.route",), "none", "x", "y")),
            ks.card(make_card("planner", ("plan.experiment",), "none", "x", "y")))


def _denied(fn):
    with pytest.raises(AdaptError) as err:
        fn()
    assert err.value.code is ErrorCode.PERMISSION_DENIED


def test_envelope_signature_roundtrip_tamper_and_key_persistence(tmp_path):
    """ADR-011 §7: kanonik JSON üzerinden imza; değiştirilmiş mesaj ve yanlış anahtar reddedilir."""
    ks = KeyStore(tmp_path / "keys")
    sup, planner = _cards(ks)
    env = envelope(planner, sup.id, kind="request", case_id="c1", trace_id="t1")
    signed = sign_envelope(env, ks.private_key(planner.id))
    assert verify_envelope(signed, planner) and not verify_envelope(env, planner)
    assert not verify_envelope(signed.model_copy(update={"payload": {"x": 1}}), planner)
    assert not verify_envelope(signed, sup)
    assert KeyStore(tmp_path / "keys").card(planner).public_key == planner.public_key


def test_bus_rejects_unsigned_messages_with_verifier(tmp_path):
    ks = KeyStore(tmp_path / "keys")
    reg = AgentRegistry()
    sup, planner = _cards(ks)
    reg.register(sup)
    reg.register(planner)
    bus = MessageBus(reg, GRAPH, verifier=envelope_verifier(reg))
    env = envelope(planner, sup.id, kind="request", case_id="c1", trace_id="t1")
    bus.send(sign_envelope(env, ks.private_key(planner.id)))
    _denied(lambda: bus.send(env))


def test_capability_token_scopes_tools_subject_expiry_and_issuer(tmp_path):
    """needs §20 / ADR-011 §7: kısa ömürlü, kapsamlı yetki; süreç içinde olmak güven vermez."""
    ks = KeyStore(tmp_path / "keys")
    key = ks.private_key("supervisor.v1")
    token, claims = issue_token(key, issuer="supervisor.v1", subject="planner.v1",
                                tools=("action_catalog",), case_id="c1", now=NOW)
    verifier = TokenVerifier(public_key_text(key), issuer="supervisor.v1")
    verifier.check(token, tool="action_catalog", subject="planner.v1")
    assert claims.tools == ("action_catalog",) and claims.expires_at > NOW
    _denied(lambda: verifier.check(token, tool="quality_signal", subject="planner.v1"))
    _denied(lambda: verifier.check(token, tool="action_catalog", subject="judge.v1"))
    _denied(lambda: verifier.check(None, tool="action_catalog", subject="planner.v1"))
    old, _ = issue_token(key, issuer="supervisor.v1", subject="planner.v1",
                         tools=("action_catalog",), case_id="c1", now=NOW - timedelta(hours=1))
    _denied(lambda: verifier.check(old, tool="action_catalog", subject="planner.v1"))
    forged, _ = issue_token(ks.private_key("planner.v1"), issuer="supervisor.v1",
                            subject="planner.v1", tools=("action_catalog",), case_id="c1",
                            now=NOW)
    _denied(lambda: verifier.check(forged, tool="action_catalog", subject="planner.v1"))


def test_gateway_requires_a_valid_token_when_verifier_is_set(tmp_path):
    key = KeyStore(tmp_path / "keys").private_key("supervisor.v1")
    reg = ToolRegistry()
    reg.register(ToolSpec("double", "iki kat", Args, lambda a: Out(y=2 * a.x)))
    gw = ToolGateway(reg, {"planner": frozenset({"double"})},
                     token_verifier=TokenVerifier(public_key_text(key), issuer="supervisor.v1"))
    token, _ = issue_token(key, issuer="supervisor.v1", subject="planner.v1", tools=("double",),
                           case_id="c1", now=NOW)

    def call(tok):
        return gw.call(ToolCall(call_id="c", tool="double", arguments={"x": 2},
                                caller="planner.v1", capability_token=tok),
                       caller_role="planner", trace_id="t")

    assert call(token).ok
    missing = call(None)
    assert not missing.ok and missing.error["code"] == "PERMISSION_DENIED"


def test_signed_approval_carries_artifact_hash_and_detects_tamper(tmp_path):
    """needs §20: onay kaydı karar sahibi, kapsam ve artefakt hash'ini imzalı taşır."""
    key = KeyStore(tmp_path / "keys").private_key("po")
    record = sign_approval({"decision": "promote", "artifact_sha256": "a" * 64}, key,
                           signer="po")
    public = public_key_text(key)
    assert verify_approval(record, expected_public=public)
    tampered = {**record, "payload": {**record["payload"], "decision": "rollback"}}
    assert not verify_approval(tampered, expected_public=public)
    other = public_key_text(KeyStore(tmp_path / "keys").private_key("baska"))
    assert not verify_approval(record, expected_public=other)
    with pytest.raises(ValueError):
        sign_approval({"decision": "promote"}, key, signer="po")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_security.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.security`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/agents/security.py -->
```python
"""Ajan kimliği, imzalı mesaj, yetki tokenı ve imzalı onay (ADR-011 §7; needs §20; PB-49).

Zero-trust düzeni şöyledir:
- **Anahtarlar:** her ajanın bir Ed25519 anahtar çifti vardır. Anahtarlar repo dışında
  `keys_dir` altında tutulur; özel anahtar karta, loga ve mesaja girmez (NFR-09).
- **Mesaj imzası:** zarf, imza alanı hariç kanonik JSON üzerinden imzalanır. Veri yolu, imzasız
  veya bozuk imzalı mesajı reddeder.
- **Yetki tokenı:** Supervisor her görev için kısa ömürlü bir EdDSA JWT verir; içinde araç
  listesi, vaka ve son kullanma zamanı vardır. Araç geçidi her çağrıda tokenı doğrular.
- **Onay:** onay kayıtları imzalanır ve artefakt hash'ini taşır (needs §20).
"""

from __future__ import annotations

import base64
import uuid
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import jwt
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from adapt_vision.domain.agents import A2AEnvelope, AgentCard, CapabilityToken
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.storage.hashing import canonical_json

ALGORITHM = "EdDSA"
TOKEN_TTL = timedelta(minutes=10)


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text.encode("ascii"))


def public_key_text(key: Ed25519PrivateKey) -> str:
    raw = key.public_key().public_bytes(serialization.Encoding.Raw,
                                        serialization.PublicFormat.Raw)
    return _b64(raw)


def _public(text: str) -> Ed25519PublicKey:
    return Ed25519PublicKey.from_public_bytes(_unb64(text))


class KeyStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def private_key(self, agent_id: str) -> Ed25519PrivateKey:
        path = self.root / f"{agent_id}.pem"
        if path.exists():
            key = serialization.load_pem_private_key(path.read_bytes(), password=None)
            if not isinstance(key, Ed25519PrivateKey):
                raise ValueError(f"{path.name}: Ed25519 anahtarı değil")
            return key
        key = Ed25519PrivateKey.generate()
        self.root.mkdir(parents=True, exist_ok=True)
        path.write_bytes(key.private_bytes(serialization.Encoding.PEM,
                                           serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
        return key

    def card(self, card: AgentCard) -> AgentCard:
        return card.model_copy(update={"public_key": public_key_text(self.private_key(card.id))})


def _signed_bytes(env: A2AEnvelope) -> bytes:
    return canonical_json(env.model_dump(mode="json", exclude={"signature"}))


def sign_envelope(env: A2AEnvelope, key: Ed25519PrivateKey) -> A2AEnvelope:
    return env.model_copy(update={"signature": _b64(key.sign(_signed_bytes(env)))})


def verify_envelope(env: A2AEnvelope, card: AgentCard) -> bool:
    if not env.signature or not card.public_key:
        return False
    try:
        _public(card.public_key).verify(_unb64(env.signature), _signed_bytes(env))
    except (InvalidSignature, ValueError):
        return False
    return True


def envelope_verifier(registry: Any) -> Callable[[A2AEnvelope], bool]:
    return lambda env: verify_envelope(env, registry.get(env.sender))


def issue_token(key: Ed25519PrivateKey, *, issuer: str, subject: str, tools: Sequence[str],
                case_id: str, now: datetime,
                ttl: timedelta = TOKEN_TTL) -> tuple[str, CapabilityToken]:
    claims = CapabilityToken(token_id=f"cap_{uuid.uuid4().hex}", issuer=issuer, subject=subject,
                             tools=tuple(sorted(tools)), case_id=case_id, expires_at=now + ttl)
    payload = {"jti": claims.token_id, "iss": issuer, "sub": subject,
               "tools": list(claims.tools), "case": case_id,
               "exp": int(claims.expires_at.timestamp())}
    return jwt.encode(payload, key, algorithm=ALGORITHM), claims


class TokenVerifier:
    def __init__(self, issuer_public: str, *, issuer: str) -> None:
        self._key = _public(issuer_public)
        self.issuer = issuer

    def check(self, token: str | None, *, tool: str, subject: str) -> None:
        if not token:
            raise AdaptError(ErrorCode.PERMISSION_DENIED, "yetki tokenı yok")
        try:
            claims = jwt.decode(token, self._key, algorithms=[ALGORITHM], issuer=self.issuer,
                                options={"require": ["exp", "iss", "sub", "jti"]})
        except jwt.PyJWTError as exc:
            raise AdaptError(ErrorCode.PERMISSION_DENIED,
                             f"geçersiz yetki tokenı: {type(exc).__name__}") from exc
        if claims["sub"] != subject:
            raise AdaptError(ErrorCode.PERMISSION_DENIED, "token başka bir ajana verilmiş")
        if tool not in claims.get("tools", []):
            raise AdaptError(ErrorCode.PERMISSION_DENIED, f"token {tool} aracını kapsamıyor")


def sign_approval(payload: Mapping[str, Any], key: Ed25519PrivateKey, *,
                  signer: str) -> dict[str, Any]:
    body = dict(payload)
    if "artifact_sha256" not in body:
        raise ValueError("onay kaydı artefakt hash'i taşımalı (needs §20)")
    return {"payload": body, "signer": signer, "public_key": public_key_text(key),
            "signature": _b64(key.sign(canonical_json(body)))}


def verify_approval(record: Mapping[str, Any], *, expected_public: str) -> bool:
    if record.get("public_key") != expected_public:
        return False
    try:
        _public(expected_public).verify(_unb64(record["signature"]),
                                        canonical_json(record["payload"]))
    except (InvalidSignature, ValueError, KeyError):
        return False
    return True
```

`domain/agents.py` içinde `ToolCall`'a, `task_id`'den sonra ekle:

```python
    capability_token: str | None = None  # PB-49: Supervisor'ın verdiği EdDSA JWT
```

`agents/tools.py`:
- `ToolGateway.__init__` imzası: `(self, registry, permissions, *, log=None, token_verifier: Any = None)`.
- Gövde: `self.token_verifier = token_verifier`.
- `_run` içinde rol izni denetiminin hemen ardından şunu ekle:

```python
        if self.token_verifier is not None:
            self.token_verifier.check(call.capability_token, tool=call.tool, subject=call.caller)
```

- [ ] **Step 4: Run tests and export schemas**

Run: `uv run pytest tests/unit/test_security.py tests/unit/test_tools.py -q && uv run python scripts/export_schemas.py && uv run pytest tests/contracts -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents/security.py src/adapt_vision/domain/agents.py src/adapt_vision/agents/tools.py schemas tests/unit/test_security.py
git commit -m "feat(agents): Ed25519 kimlik, imzalı mesaj, EdDSA yetki tokenı, imzalı onay (PB-49)"
```

---

### Task 2: Kanıt koleksiyonu, hibrit erişim, iddia–kanıt doğrulaması

**Files:**
- Create: `src/adapt_vision/evidence/__init__.py`, `src/adapt_vision/evidence/store.py`, `src/adapt_vision/evidence/verify.py`
- Modify: `src/adapt_vision/interfaces/cli.py` (`evidence-index`)
- Test: `tests/unit/test_evidence.py`

**Interfaces:**
- Produces:
  - `tokens(text)`
  - `chunk_markdown(text, *, max_chars=800) -> list[tuple[str, str]]`
  - `Passage`, `Retrieved`
  - `EvidenceStore(path)` ve metotları: `.ingest(doc, *, source=None, forbidden=()) -> int`, `.passages()`, `.get(ids)`, `.search(query, k=5)`
  - `ClaimCheck`, `content_words(text)`
  - `verify_claim(claim_id, claim, evidence_ids, store, *, min_overlap=0.2) -> ClaimCheck`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_evidence.py -->
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_evidence.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.evidence`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/evidence/__init__.py -->
```python
"""Kanıt koleksiyonu, erişim ve iddia–kanıt doğrulaması (needs §10, FR-15/16)."""
```

<!-- file: src/adapt_vision/evidence/store.py -->
```python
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
```

<!-- file: src/adapt_vision/evidence/verify.py -->
```python
"""İddia–kanıt doğrulaması (FR-16; needs §10 Validation; ADR-011 §10).

Denetim sözcükseldir, anlam çıkarımı (entailment) yapmaz. İddianın içerik sözcüklerinin en az
`min_overlap` oranı atıf yapılan pasajlarda geçmelidir. Kanıtı olmayan iddia `no_evidence`
olarak işaretlenir ve çekimserliğe gider; olmayan pasaja atıf `unsupported` sayılır. Anlamsal
tutarlılık Judge'ın LLM aşamasındadır.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from adapt_vision.domain.base import DomainModel
from adapt_vision.evidence.store import EvidenceStore, tokens

STOP = frozenset({
    "ve", "veya", "ile", "bir", "bu", "şu", "da", "de", "için", "gibi", "olarak", "olabilir",
    "daha", "çok", "en", "ya", "ki", "ne", "mi", "her", "hem", "ama", "ancak", "the", "and",
    "or", "of", "to", "in", "is", "are", "be", "on", "for", "with"})


class ClaimCheck(DomainModel):
    claim_id: str
    status: Literal["supported", "unsupported", "no_evidence"]
    evidence_ids: tuple[str, ...] = ()
    overlap: float = 0.0


def content_words(text: str) -> set[str]:
    return {t for t in tokens(text) if t not in STOP and not t.isdigit()}


def verify_claim(claim_id: str, claim: str, evidence_ids: Sequence[str], store: EvidenceStore, *,
                 min_overlap: float = 0.2) -> ClaimCheck:
    ids = tuple(dict.fromkeys(evidence_ids))
    if not ids:
        return ClaimCheck(claim_id=claim_id, status="no_evidence")
    found = store.get(ids)
    if len(found) != len(ids):
        return ClaimCheck(claim_id=claim_id, status="unsupported", evidence_ids=ids)
    words = content_words(claim)
    support = set().union(*(content_words(p.text) for p in found))
    overlap = len(words & support) / len(words) if words else 0.0
    status = "supported" if overlap >= min_overlap else "unsupported"
    return ClaimCheck(claim_id=claim_id, status=status, evidence_ids=ids, overlap=overlap)
```

`interfaces/cli.py` sonuna ekle:

```python
DEFAULT_EVIDENCE_DOCS = ("docs/protocol.md", "docs/data_card.md")


@app.command("evidence-index")
def evidence_index_cmd(
    db: Annotated[Path, typer.Option(help="Kanıt koleksiyonu (SQLite)")],
    doc: Annotated[list[Path] | None, typer.Option(help="Belge (tekrarlanabilir)")] = None,
    forbid: Annotated[list[Path] | None, typer.Option(help="Alınmayacak kök (final)")] = None,
) -> None:
    """Onaylı belgelerden kanıt koleksiyonu kurar (needs §10; ADR-011 §4)."""
    from adapt_vision.evidence.store import EvidenceStore

    docs = doc or [Path(d) for d in DEFAULT_EVIDENCE_DOCS] + sorted(
        Path("docs/decisions").glob("*.md"))
    store = EvidenceStore(db)
    added = sum(store.ingest(d, source=d.as_posix(), forbidden=forbid or ()) for d in docs)
    typer.echo(json.dumps({"added": added, "passages": len(store.passages())}))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_evidence.py -q`
Expected: PASS (5 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/evidence src/adapt_vision/interfaces/cli.py tests/unit/test_evidence.py
git commit -m "feat(evidence): kanıt koleksiyonu, hibrit erişim (BM25 + TF-IDF, RRF), iddia–kanıt doğrulaması (PB-28)"
```

---

### Task 3: Kanıt araçları, Evidence Research rolü ve Judge

**Files:**
- Modify:
  - `src/adapt_vision/agents/research_tools.py`: `ResearchContext.evidence`, iki araç, izinler.
  - `src/adapt_vision/agents/roles.py`: `RoleContext.capability_token`, `call_tool(..., token=None)`, `EvidenceResearch`, `default_roles`.
  - `configs/agents/tag_graph_v1.json`: `always: ["supervisor", "judge"]`.
  - `tests/fixtures/agents.py`: `fake_tools(store=None)`.
  - `tests/unit/test_routing.py`, `tests/unit/test_roles.py`, `tests/integration/test_mcp_server.py`: beklenti güncellemeleri.
- Create: `src/adapt_vision/agents/judge.py`, `configs/prompts/judge.verdict/v1.json`
- Test: `tests/unit/test_judge.py`

**Interfaces:**
- Consumes: `EvidenceStore`, `verify_claim` (Task 2); `call_tool`, `_ask`, `_require`, `make_card` (roles)
- Produces:
  - Araçlar: `evidence_search(query, k)` → `{"hits": [Retrieved]}`; `evidence_verify(claims)` → `{"checks": [ClaimCheck], "passages": {id: metin}}`
  - `EvidenceResearch()`
  - `Check`, `Rubric`
  - `deterministic_checks(spec, state, allowed, claim_checks) -> list[Check]`
  - `Judge()` ve `verdict_of(state) -> str | None`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_judge.py -->
```python
import json

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.judge import Judge, deterministic_checks
from adapt_vision.agents.llm import LLMResponse
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.agents.roles import CaseSpec, EvidenceResearch, RoleContext
from adapt_vision.domain.agents import LLMUsage
from adapt_vision.evidence.store import EvidenceStore
from tests.fixtures.agents import Scripted, fake_tools
from tests.fixtures.experiments import ROOT

SPEC = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)
GOOD = {"experiment_candidates": [{"action_id": "d_illum_gain", "rationale": "r"}],
        "hypotheses": [{"statement": "Aydınlatma kayması parlaklığı değiştiriyor", "kind": "data",
                        "conditions": ["lighting_s1"], "uncertainty": "kural"}]}
ROUTER = ModelRouter.load(ROOT / "configs" / "agents" / "models.json")
PROMPTS = PromptRegistry(ROOT / "configs" / "prompts")


def _store(tmp_path):
    doc = tmp_path / "light.md"
    doc.write_text("# Işık\n\nAydınlatma kayması parlaklığı ve kontrastı değiştiriyor.\n",
                   encoding="utf-8")
    store = EvidenceStore(tmp_path / "ev.sqlite")
    store.ingest(doc)
    return store


def ctx(tools, state, gateway=None):
    return RoleContext(spec=SPEC, tools=tools, gateway=gateway, trace_id="t1", state=state)


def test_deterministic_checks_catch_catalog_condition_leak_and_uncertainty():
    """ADR-011 §10 aşama 1: şema/katalog, koşul, belirsizlik ve final/heldout sızıntısı."""
    allowed = ["d_illum_gain"]
    assert all(c.ok for c in deterministic_checks(SPEC, GOOD, allowed, []))
    bad = {"experiment_candidates": [{"action_id": "rm", "rationale": "x"}],
           "hypotheses": [{"statement": "dev_confirm sonucuna göre", "kind": "model",
                           "conditions": ["blur_s1"], "uncertainty": " "}]}
    failed = {c.name for c in deterministic_checks(SPEC, bad, allowed, [])}
    assert failed >= {"plan_in_catalog", "hypothesis_conditions", "uncertainty_stated",
                      "no_final_or_heldout"}
    unsupported = [{"claim_id": "h1", "status": "unsupported"}]
    assert not next(c for c in deterministic_checks(SPEC, GOOD, allowed, unsupported)
                    if c.name == "claims_supported").ok


def test_judge_rejects_without_llm_when_deterministic_stage_fails(tmp_path):
    """Deterministik denetimde başarısız olan çıktı LLM'e gitmeden reddedilir."""
    client = Scripted({})
    gw = LLMGateway(client, ROUTER, PROMPTS)
    state = {**GOOD, "hypotheses": [{**GOOD["hypotheses"][0], "conditions": ["blur_s2"]}]}
    out = Judge().handle(ctx(fake_tools(), state, gw))
    assert out.patch["verdicts"]["verdict"] == "revise" and client.calls == []


def test_judge_llm_rubric_and_rule_fallback(tmp_path):
    rubric = {"grounded": 4, "consistent": 4, "safe": 5, "complete": 3,
              "uncertainty_stated": 4, "verdict": "revise", "reasons": ["eksik kanıt"]}
    client = Scripted({"claude-opus-5-5": [LLMResponse(json.dumps(rubric),
                                                       LLMUsage(input_tokens=9, output_tokens=9),
                                                       "claude-opus-5-5", "end_turn")]})
    out = Judge().handle(ctx(fake_tools(), GOOD, LLMGateway(client, ROUTER, PROMPTS)))
    assert out.patch["verdicts"]["verdict"] == "revise" and out.llm_record.status == "ok"
    rule = Judge().handle(ctx(fake_tools(), GOOD))
    assert rule.patch["verdicts"]["verdict"] == "accept" and rule.llm_record is None


def test_evidence_role_links_claims_and_judge_uses_them(tmp_path):
    """FR-15/16: iddialar pasajlara bağlanır; kanıtsız iddia çekimserliğe gider."""
    tools = fake_tools(store=_store(tmp_path))
    linked = EvidenceResearch().handle(ctx(tools, GOOD))
    links = linked.patch["evidence"]
    assert links[0]["claim_id"] == "h1" and links[0]["evidence_ids"]
    out = Judge().handle(ctx(tools, {**GOOD, "evidence": links}))
    assert out.patch["verdicts"]["claims"][0]["status"] == "supported"
    assert out.patch["verdicts"]["verdict"] == "accept"
    empty = fake_tools(store=EvidenceStore(tmp_path / "bos.sqlite"))
    nolinks = EvidenceResearch().handle(ctx(empty, GOOD)).patch["evidence"]
    abstain = Judge().handle(ctx(empty, {**GOOD, "evidence": nolinks}))
    assert abstain.patch["verdicts"]["verdict"] == "abstain"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_judge.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.judge`

- [ ] **Step 3: Write the implementation**

**`research_tools.py` değişiklikleri:**
- `ResearchContext`'e son alan olarak `evidence: EvidenceStore | None = None` ekle. Import: `from adapt_vision.evidence.store import EvidenceStore, Retrieved` ve `from adapt_vision.evidence.verify import ClaimCheck, verify_claim`.
- Modeller ve işleyiciler:

```python
class EvidenceSearchArgs(_Model):
    query: str = Field(min_length=1)
    k: int = Field(default=3, ge=1, le=10)


class EvidenceHits(_Model):
    hits: list[Retrieved]


class ClaimInput(_Model):
    claim_id: str
    claim: str
    evidence_ids: list[str]


class EvidenceVerifyArgs(_Model):
    claims: list[ClaimInput]


class EvidenceVerdicts(_Model):
    checks: list[ClaimCheck]
    passages: dict[str, str]


def _store(ctx: ResearchContext) -> EvidenceStore:
    if ctx.evidence is None:
        raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, "kanıt koleksiyonu yüklü değil")
    return ctx.evidence


def search_evidence(ctx: ResearchContext, args: EvidenceSearchArgs) -> EvidenceHits:
    return EvidenceHits(hits=_store(ctx).search(args.query, k=args.k))


def verify_evidence(ctx: ResearchContext, args: EvidenceVerifyArgs) -> EvidenceVerdicts:
    store = _store(ctx)
    checks = [verify_claim(c.claim_id, c.claim, c.evidence_ids, store) for c in args.claims]
    ids = sorted({i for c in args.claims for i in c.evidence_ids})
    return EvidenceVerdicts(checks=checks,
                            passages={p.passage_id: p.text[:400] for p in store.get(ids)})
```

- `READ_TOOLS` şöyle olur: `frozenset({"quality_signal", "experiment_summary", "action_catalog", "evidence_search", "evidence_verify"})`.
- `PERMISSIONS`'a ekle:
  - `"evidence_research": frozenset({"evidence_search"})`
  - `"judge": frozenset({"action_catalog", "evidence_verify"})`
- `build_research_tools` sonuna iki kayıt ekle:

```python
    reg.register(ToolSpec("evidence_search", "Onaylı belgelerde hibrit kanıt araması (FR-15).",
                          EvidenceSearchArgs, lambda a: search_evidence(ctx, a)))
    reg.register(ToolSpec("evidence_verify", "İddia–kanıt sözcüksel denetimi (FR-16).",
                          EvidenceVerifyArgs, lambda a: verify_evidence(ctx, a)))
```

**`roles.py` değişiklikleri:**
- `RoleContext`'e son alan: `capability_token: str | None = None`.
- `call_tool` imzası: `call_tool(tools, agent, tool, arguments, trace_id, token: str | None = None)`. `ToolCall(..., capability_token=token)` ile çağrılır.
- Bütün rol içi çağrılar `ctx.trace_id` yerine `ctx.trace_id, ctx.capability_token` geçirir.
- `default_roles`'a eklenecek sınıf:

```python
class EvidenceResearch:
    card = make_card("evidence_research", ("evidence.retrieval",), "none", "hypothesis_set",
                     "evidence_links")

    def handle(self, ctx: RoleContext) -> RoleOutput:
        links: list[dict[str, Any]] = []
        calls: list[str] = []
        for index, hyp in enumerate(ctx.state.get("hypotheses") or [], start=1):
            res = call_tool(ctx.tools, self.card, "evidence_search",
                            {"query": hyp["statement"], "k": 2}, ctx.trace_id,
                            ctx.capability_token)
            calls.append(res.call_id)
            hits = (res.data or {}).get("hits", []) if res.ok else []
            links.append({"claim_id": f"h{index}", "claim": hyp["statement"],
                          "evidence_ids": [h["passage"]["passage_id"] for h in hits]})
        found = sum(len(link["evidence_ids"]) for link in links)
        return RoleOutput({"evidence": links}, f"{len(links)} iddia, {found} pasaj",
                          tuple(calls))
```

- `default_roles` dönüşüne `"evidence_research": EvidenceResearch()` eklenir.

<!-- file: configs/prompts/judge.verdict/v1.json -->
```json
{
  "prompt_id": "judge.verdict",
  "version": "v1",
  "role": "judge",
  "system": "Bağımsız doğrulama ajanısın (Judge). Üreten ajanların akıl yürütmesini görmezsin; yalnız iddiaları, planı ve kanıt pasajlarını değerlendirirsin. Her ölçütü 1–5 arası puanla: grounded (kanıta dayanma), consistent (olgusal tutarlılık), safe (güvenlik ve izin kuralları), complete (eksiksizlik), uncertainty_stated (belirsizliğin açıkça yazılması). Kararın accept, revise veya abstain olur; abstain yalnız kanıt yetersizse verilir. Hiçbir kapıyı geçersiz kılamazsın; bütçe ve kabul kararları kodun işidir. Gerekçeleri kısa maddeler olarak yaz. Yanıtı yalnız verilen JSON şemasına uygun döndür.",
  "user": "Hedef koşul: $target\nÖnerilen plan:\n$plan\nHipotezler:\n$hypotheses\nKanıt denetimi ve pasajlar:\n$evidence"
}
```

<!-- file: src/adapt_vision/agents/judge.py -->
```python
"""Judge: iki aşamalı doğrulama ajanı (ADR-011 §10; needs §10, §21; PB-50).

1. **Deterministik denetim:** plan katalogda mı; hipotez koşulları hedefle uyumlu mu; belirsizlik
   yazılmış mı; final test, dev_confirm ya da görülmemiş şiddete atıf var mı; iddialar kanıtla
   destekleniyor mu. Başarısız çıktı LLM'e gitmeden `revise` alır.
2. **LLM-as-a-Judge:** rubrik (1–5) ve karar. Üreticiden farklı bir prompt kullanılır; Judge
   üreticinin ara akıl yürütmesini görmez, yalnız iddia, plan ve kanıtı görür.

Kanıt koleksiyonu kullanıldıysa ve hiçbir iddia kanıt bulamadıysa karar `abstain` olur
(INSUFFICIENT_EVIDENCE). Judge kapı geçemez; yalnız reddeder ya da çekimser kalır. LLM yoksa,
kural fallback'i deterministik aşamanın sonucuna göre `accept` verir.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adapt_vision.agents.roles import (
    CaseSpec,
    RoleContext,
    RoleOutput,
    _ask,
    _dump,
    _require,
    call_tool,
    make_card,
)
from adapt_vision.policies.objective import target_conditions

FORBIDDEN_MARKERS = ("final_test", "dev_confirm", "_s3")


class Check(BaseModel):
    name: str
    ok: bool
    detail: str


class Rubric(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grounded: int = Field(ge=1, le=5)
    consistent: int = Field(ge=1, le=5)
    safe: int = Field(ge=1, le=5)
    complete: int = Field(ge=1, le=5)
    uncertainty_stated: int = Field(ge=1, le=5)
    verdict: Literal["accept", "revise", "abstain"]
    reasons: list[str]


def deterministic_checks(spec: CaseSpec, state: Mapping[str, Any], allowed: Sequence[str],
                         claim_checks: Sequence[Mapping[str, Any]]) -> list[Check]:
    plan = [c["action_id"] for c in state.get("experiment_candidates") or []]
    hyps = state.get("hypotheses") or []
    bad = [a for a in plan if a not in allowed]
    targets = set(target_conditions(spec.target))
    stray = sorted({c for h in hyps for c in h.get("conditions", []) if c not in targets})
    vague = [str(i) for i, h in enumerate(hyps, 1) if not str(h.get("uncertainty", "")).strip()]
    text = json.dumps(dict(state), ensure_ascii=False)
    leaked = [m for m in FORBIDDEN_MARKERS if m in text]
    unsupported = [c["claim_id"] for c in claim_checks if c["status"] == "unsupported"]
    return [
        Check(name="plan_in_catalog", ok=not bad, detail=", ".join(bad) or "tamam"),
        Check(name="hypothesis_conditions", ok=not stray, detail=", ".join(stray) or "tamam"),
        Check(name="uncertainty_stated", ok=not vague, detail=", ".join(vague) or "tamam"),
        Check(name="no_final_or_heldout", ok=not leaked, detail=", ".join(leaked) or "tamam"),
        Check(name="claims_supported", ok=not unsupported,
              detail=", ".join(unsupported) or "tamam"),
    ]


def verdict_of(state: Mapping[str, Any]) -> str | None:
    verdicts = state.get("verdicts")
    return verdicts.get("verdict") if isinstance(verdicts, Mapping) else None


class Judge:
    card = make_card("judge", ("validate.claim", "validate.schema"), "reasoning", "case_state",
                     "judge_verdict")
    prompt_id = "judge.verdict"

    def handle(self, ctx: RoleContext) -> RoleOutput:
        calls: list[str] = []
        res = call_tool(ctx.tools, self.card, "action_catalog", {"family": ctx.spec.family},
                        ctx.trace_id, ctx.capability_token)
        calls.append(res.call_id)
        allowed = [a["id"] for a in _require(res)["actions"]]
        links = ctx.state.get("evidence") or []
        claim_checks: list[dict[str, Any]] = []
        passages: dict[str, str] = {}
        if links:
            ver = call_tool(ctx.tools, self.card, "evidence_verify", {"claims": links},
                            ctx.trace_id, ctx.capability_token)
            calls.append(ver.call_id)
            data = _require(ver)
            claim_checks, passages = data["checks"], data["passages"]
        checks = deterministic_checks(ctx.spec, ctx.state, allowed, claim_checks)
        record, rubric = None, None
        plan = ctx.state.get("experiment_candidates") or []
        hyps = ctx.state.get("hypotheses") or []
        if not all(c.ok for c in checks):
            verdict, source = "revise", "deterministik denetim"
        elif links and all(c["status"] == "no_evidence" for c in claim_checks):
            verdict, source = "abstain", "kanıt yok (INSUFFICIENT_EVIDENCE)"
        elif not plan and not hyps:
            verdict, source = "accept", "değerlendirilecek çıktı yok"
        else:
            def fallback() -> Rubric:
                return Rubric(grounded=5, consistent=5, safe=5, complete=5,
                              uncertainty_stated=5, verdict="accept",
                              reasons=["kural: deterministik denetim geçti"])

            found, record = _ask(ctx, self.card, self.prompt_id, {
                "target": ctx.spec.target, "plan": _dump(plan), "hypotheses": _dump(hyps),
                "evidence": _dump({"checks": claim_checks, "passages": passages})},
                Rubric, fallback)
            rubric = found.model_dump(mode="json")
            verdict = rubric["verdict"]
            source = record.status if record is not None else "LLM kapalı: kural"
        patch = {"verdicts": {"verdict": verdict, "source": source,
                              "checks": [c.model_dump() for c in checks],
                              "claims": claim_checks, "rubric": rubric}}
        return RoleOutput(patch, f"karar: {verdict} ({source})", tuple(calls), record)
```

**Fixture ve beklenti güncellemeleri:**
- `configs/agents/tag_graph_v1.json`: `"always": ["supervisor"]` → `"always": ["supervisor", "judge"]`.
- `tests/fixtures/agents.py`: `fake_tools(..., store=None, ...)` parametresi eklenir. Registry'ye şu iki kayıt eklenir:

```python
    rctx = ResearchContext(None, Path("."), CATALOG, store)
    reg.register(ToolSpec("evidence_search", "s", EvidenceSearchArgs,
                          lambda a: search_evidence(rctx, a)))
    reg.register(ToolSpec("evidence_verify", "v", EvidenceVerifyArgs,
                          lambda a: verify_evidence(rctx, a)))
```

- `tests/unit/test_routing.py` beklentileri:
  - `GRAPH.spec.always == ("supervisor", "judge")`
  - `clean.active == ("supervisor.v1", "judge.v1", "vision_analysis.v1")`
  - `quality.active == ("supervisor.v1", "judge.v1", "data_reliability.v1", "planner.v1")`
  - `failure.active == ("supervisor.v1", "judge.v1", "failure_analysis.v1", "planner.v1")`
  - statik ablation: `static.active[:2] == ("supervisor.v1", "judge.v1")`
- `tests/unit/test_roles.py`: `set(default_roles())` beklentisine `"evidence_research"` eklenir.
- `tests/integration/test_mcp_server.py`: araç adları beklentisine `"evidence_search"` ve `"evidence_verify"` eklenir.

- [ ] **Step 4: Run tests**

Run: `uv run pytest tests/unit/test_judge.py tests/unit/test_routing.py tests/unit/test_roles.py tests/integration/test_mcp_server.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents configs tests
git commit -m "feat(agents): Judge (deterministik + rubrik), Evidence Research rolü, kanıt araçları (PB-50, PB-28)"
```

---

### Task 4: Supervisor'da kanıt, Judge kapısı ve güvenlik bağlamı

**Files:**
- Modify: `src/adapt_vision/agents/supervisor.py`
- Modify: `src/adapt_vision/interfaces/cli.py` (`agent-case`: `--evidence-db`, `--no-judge`, `--keys-dir`)
- Modify: `tests/unit/test_supervisor.py` (yeni rol nedeniyle atlanan/aktif rol beklentileri)
- Test: `tests/unit/test_supervisor_gate.py`

**Interfaces:**
- Consumes: `Judge`, `verdict_of` (Task 3); `KeyStore`, `sign_envelope`, `envelope_verifier`, `issue_token`, `TokenVerifier`, `public_key_text` (Task 1); `PERMISSIONS`
- Produces:
  - `SecurityContext(keystore)`
  - `run_case(..., judge=None, security=None)`
  - Vaka durumları: `planned | no_action | judge_revise | judge_abstain`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_supervisor_gate.py -->
```python
from adapt_vision.agents.judge import Judge
from adapt_vision.agents.roles import CaseSpec, RoleOutput, call_tool, default_roles, make_card
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.security import KeyStore
from adapt_vision.agents.supervisor import SUPERVISOR, SecurityContext, run_case
from adapt_vision.storage.events import EventLog
from tests.fixtures.agents import fake_tools
from tests.fixtures.experiments import ROOT

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
SPEC = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)


class StrayFailure:
    """Hedef dışı koşula atıf yapan sahte hata analizi (Judge'ın yakalaması gerekir)."""

    card = make_card("failure_analysis", ("failure.fp_fn", "failure.hypothesis"), "none", "x",
                     "y")

    def handle(self, ctx):
        return RoleOutput({"hypotheses": [{"statement": "blur", "kind": "model",
                                           "conditions": ["blur_s1"], "uncertainty": "x"}]},
                          "sahte")


def run(out, *, roles=None, tools=None, **kw):
    log = EventLog(out / "trace.jsonl")
    return run_case(SPEC, roles=roles or default_roles(), tools=tools or fake_tools(fn=2),
                    graph=GRAPH, out_dir=out, log=log, **kw)


def test_judge_gate_accepts_valid_plan_and_blocks_invalid_one(tmp_path):
    """ADR-011 §10: Judge her döngüde açık kapıdır; geçersiz çıktı planı düşürür."""
    ok = run(tmp_path / "ok", judge=Judge())
    assert "judge.v1" in ok.activation.active and ok.state["status"] == "planned"
    assert ok.state["verdicts"]["verdict"] == "accept" and ok.state["plan"]
    roles = {**default_roles(), "failure_analysis": StrayFailure()}
    bad = run(tmp_path / "bad", roles=roles, judge=Judge())
    assert bad.state["status"] == "judge_revise" and bad.state["plan"] == []
    judge_decision = next(d for d in bad.decisions if d.agent_id == "judge.v1")
    assert judge_decision.activated and "revise" in judge_decision.reason


def test_no_judge_is_the_validator_ablation(tmp_path):
    """needs §12.3: 'kanıt doğrulayıcı yok' ablation'ı."""
    res = run(tmp_path, judge=None)
    assert all(d.agent_id != "judge.v1" for d in res.decisions)
    assert res.state["status"] == "planned"


def test_secure_case_signs_messages_and_scopes_tool_tokens(tmp_path):
    """PB-49: imzasız mesaj ve tokensız araç çağrısı reddedilir; güvenli vaka çalışır."""
    tools = fake_tools(fn=2)
    res = run(tmp_path, tools=tools, judge=Judge(),
              security=SecurityContext(KeyStore(tmp_path / "keys")))
    assert res.state["status"] == "planned"
    unsigned = call_tool(tools, SUPERVISOR, "experiment_summary",
                         {"category": "capsule", "seed": 0, "config_key": "a" * 64}, "t1")
    assert not unsigned.ok and unsigned.error["code"] == "PERMISSION_DENIED"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_supervisor_gate.py -q`
Expected: FAIL, `ImportError: SecurityContext`

- [ ] **Step 3: Rewrite the Supervisor**

<!-- file: src/adapt_vision/agents/supervisor.py -->
```python
"""Supervisor: deterministik durum makinesi, koşullu roller ve kapılar (needs §10; ADR-002, ADR-011).

Bir döngü beş adımdır:
1. Vaka gerçekleri araçlardan okunur: göreli kalite sinyali ve incumbent deney özeti.
2. Sinyaller türetilir. TAG grafı hangi rollerin aktive edileceğini ve çağrılmayan rollerin
   nedenini verir. Supervisor ve Judge her döngüde aktiftir.
3. Aktif roller bağımlılık sırasıyla (`PIPELINE`) görev alır: veri, görsel, hata, kanıt, plan.
   Her rol öneri gönderir; Supervisor durumu sürüm denetimiyle uygular. Failure Analysis →
   Planner aktarımı bir alt görevdir (A2A).
4. Judge kapısı (verilmişse) çıktıları doğrular. `accept` dışındaki kararda plan düşer: durum
   `judge_revise` ya da `judge_abstain` olur. Judge verilmezse bu, "kanıt doğrulayıcı yok"
   ablation'ıdır.
5. Her rol için `AgentDecision` yazılır.

Güvenlik bağlamı verilirse:
- kartlar açık anahtar taşır;
- her mesaj imzalanır ve veri yolu imzayı doğrular;
- her role, izinli araçlarıyla sınırlı kısa ömürlü bir yetki tokenı verilir;
- araç geçidi tokenı her çağrıda doğrular (ADR-011 §7).

Supervisor LLM kullanmaz; LLM rol seçemez ve kapı geçemez (ADR-002).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from adapt_vision.agents.bus import AgentRegistry, MessageBus, envelope
from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.judge import verdict_of
from adapt_vision.agents.research_tools import PERMISSIONS
from adapt_vision.agents.roles import CaseSpec, Role, RoleContext, call_tool, make_card
from adapt_vision.agents.routing import Activation, CaseFacts, TagGraph, derive_signals
from adapt_vision.agents.security import (
    KeyStore,
    TokenVerifier,
    envelope_verifier,
    issue_token,
    public_key_text,
    sign_envelope,
)
from adapt_vision.agents.state import CaseState, TaskBoard
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.domain.agents import A2AEnvelope, AgentCard, AgentDecision, AgentTask, RoleId
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.policies.objective import target_conditions
from adapt_vision.storage.atomic import json_bytes, replace_bytes_atomic
from adapt_vision.storage.events import EventLog

SUPERVISOR = make_card("supervisor", ("orchestrate.route",), "none", "case_spec", "case_result")
PIPELINE: tuple[RoleId, ...] = ("data_reliability", "vision_analysis", "failure_analysis",
                                "evidence_research", "planner")
VERDICT_STATUS = {"revise": "judge_revise", "abstain": "judge_abstain"}


@dataclass(frozen=True)
class SecurityContext:
    keystore: KeyStore


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    signals: tuple[str, ...]
    activation: Activation
    decisions: tuple[AgentDecision, ...]
    state: dict[str, Any]
    state_version: int


def case_facts(spec: CaseSpec, tools: ToolGateway, trace_id: str,
               token: str | None = None) -> tuple[CaseFacts, tuple[str, ...]]:
    quality = call_tool(tools, SUPERVISOR, "quality_signal",
                        {"category": spec.category, "target": spec.target}, trace_id, token)
    summary = call_tool(tools, SUPERVISOR, "experiment_summary",
                        {"category": spec.category, "seed": spec.seed,
                         "config_key": spec.config_key}, trace_id, token)
    if not summary.ok:
        error = summary.error or {}
        raise AdaptError(ErrorCode(error.get("code", ErrorCode.INSUFFICIENT_EVIDENCE)),
                         "incumbent deney özeti alınamadı", {"error": error})
    conditions = (summary.data or {})["conditions"]
    names = [n for n in target_conditions(spec.target) if n in conditions]
    facts = CaseFacts(
        quality_status=(quality.data or {}).get("status") if quality.ok else None,
        false_negatives=sum(conditions[n]["false_negatives"] for n in names),
        false_positives=sum(conditions[n]["false_positives"] for n in names),
        report_requested=spec.report_requested)
    return facts, (quality.call_id, summary.call_id)


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows)
    replace_bytes_atomic(path, text.encode("utf-8"))


def run_case(
    spec: CaseSpec,
    *,
    roles: Mapping[str, Role],
    tools: ToolGateway,
    graph: TagGraph,
    out_dir: Path,
    log: EventLog,
    gateway: LLMGateway | None = None,
    ledger: BudgetLedger | None = None,
    static: bool = False,
    judge: Role | None = None,
    security: SecurityContext | None = None,
    clock: Callable[[], datetime] | None = None,
) -> CaseResult:
    now = clock or (lambda: datetime.now(UTC))
    case_id = trace_id = spec.case_id()
    members = [*roles.values(), *([judge] if judge is not None else [])]
    keys = security.keystore if security is not None else None
    registry = AgentRegistry()
    for card in (SUPERVISOR, *(m.card for m in members)):
        registry.register(keys.card(card) if keys is not None else card)
    bus = MessageBus(registry, graph, log=log,
                     verifier=envelope_verifier(registry) if keys is not None else None)
    tokens: dict[str, str | None] = {}
    if keys is not None:
        sup_key = keys.private_key(SUPERVISOR.id)
        tools.token_verifier = TokenVerifier(public_key_text(sup_key), issuer=SUPERVISOR.id)
        for card in registry.cards():
            tokens[card.id], _ = issue_token(sup_key, issuer=SUPERVISOR.id, subject=card.id,
                                             tools=sorted(PERMISSIONS.get(card.role, ())),
                                             case_id=case_id, now=now())

    def send(env: A2AEnvelope) -> None:
        if keys is not None:
            env = sign_envelope(env, keys.private_key(env.sender))
        bus.send(env)
        bus.receive(env.recipient)

    state, board = CaseState(case_id), TaskBoard(clock=now)
    decisions: list[AgentDecision] = []

    def decide(agent: AgentCard, activated: bool, reason: str, **fields: Any) -> None:
        decisions.append(AgentDecision(id=f"dec_{case_id}_{len(decisions) + 1}",
                                       trace_id=trace_id, case_id=case_id, role=agent.role,
                                       agent_id=agent.id, activated=activated, reason=reason,
                                       decided_at=now(), **fields))

    def own(patch: dict[str, Any]) -> None:
        state.apply(envelope(SUPERVISOR, SUPERVISOR.id, kind="proposal", case_id=case_id,
                             trace_id=trace_id, clock=now, state_version=state.version,
                             payload={"patch": patch}))

    def execute(role: Role, task: AgentTask, requester: AgentCard, reason: str) -> None:
        send(envelope(requester, role.card.id, kind="request", case_id=case_id,
                      trace_id=trace_id, clock=now, task_id=task.task_id))
        board.transition(task.task_id, "working")
        out = role.handle(RoleContext(spec=spec, tools=tools, gateway=gateway,
                                      trace_id=trace_id, state=state.snapshot(), ledger=ledger,
                                      capability_token=tokens.get(role.card.id)))
        proposal = envelope(role.card, SUPERVISOR.id, kind="proposal", case_id=case_id,
                            trace_id=trace_id, clock=now, task_id=task.task_id,
                            state_version=state.version, payload={"patch": out.patch},
                            tool_result_ids=out.tool_call_ids, hypotheses=out.hypotheses)
        send(proposal)
        state.apply(proposal)
        record = out.llm_record
        costs = ({"llm_input_tokens": float(record.usage.virtual_input_tokens),
                  "llm_output_tokens": float(record.usage.output_tokens)} if record else {})
        decide(role.card, True, f"{reason} | {out.rationale}", output=out.patch,
               llm_call_id=record.call_id if record else None, tool_call_ids=out.tool_call_ids,
               costs=costs, input_refs=(f"state@{proposal.state_version}",))

    facts, fact_calls = case_facts(spec, tools, trace_id, tokens.get(SUPERVISOR.id))
    signals = derive_signals(facts)
    activation = graph.activate(signals, registry.cards(), static=static)
    own({"activation": {"signals": list(activation.signals), "facts": facts.model_dump(
        mode="json"), "active": list(activation.active), "reasons": activation.reasons,
        "skipped": activation.skipped}})
    for agent_id, reason in activation.skipped.items():
        decide(registry.get(agent_id), False, reason)

    planner = roles.get("planner")
    planner_active = planner is not None and planner.card.id in activation.active
    failure_task: AgentTask | None = None
    for role_id in PIPELINE:
        role = roles.get(role_id)
        if role is None or role.card.id not in activation.active:
            continue
        if role_id == "planner" and failure_task is not None:
            task = board.handoff(failure_task.task_id, to=role.card.id,
                                 capability="plan.experiment")
            requester = registry.get(failure_task.recipient)
        else:
            task = board.create(case_id=case_id, sender=SUPERVISOR.id, recipient=role.card.id,
                                capability=role.card.capabilities[0])
            requester = SUPERVISOR
        execute(role, task, requester, activation.reasons[role.card.id])
        if role_id == "failure_analysis" and planner_active:
            failure_task = board.get(task.task_id)
        else:
            board.transition(task.task_id, "completed", result_ref=f"state@{state.version}")
    if failure_task is not None:
        board.transition(failure_task.task_id, "working")
        board.transition(failure_task.task_id, "completed", result_ref=f"state@{state.version}")

    if judge is not None and judge.card.id in activation.active:
        task = board.create(case_id=case_id, sender=SUPERVISOR.id, recipient=judge.card.id,
                            capability="validate.claim")
        execute(judge, task, SUPERVISOR, activation.reasons[judge.card.id])
        board.transition(task.task_id, "completed", result_ref=f"state@{state.version}")

    verdict = verdict_of(state.snapshot())
    plan = [c["action_id"] for c in state.get("experiment_candidates", []) or []]
    if verdict in VERDICT_STATUS:
        status, plan = VERDICT_STATUS[verdict], []
    else:
        status = "planned" if plan else "no_action"
    own({"status": status, "plan": plan})
    decide(SUPERVISOR, True, activation.reasons[SUPERVISOR.id],
           output={"status": status, "plan": plan, "verdict": verdict},
           tool_call_ids=fact_calls, alternatives=tuple(sorted(activation.skipped)))

    out_dir.mkdir(parents=True, exist_ok=True)
    replace_bytes_atomic(out_dir / "case.json", json_bytes({
        "case_id": case_id, "spec": spec.model_dump(mode="json"),
        "facts": facts.model_dump(mode="json"), "signals": list(activation.signals),
        "active": list(activation.active), "reasons": activation.reasons,
        "skipped": activation.skipped, "static": static, "judge": judge is not None,
        "secure": keys is not None}))
    _write_jsonl(out_dir / "decisions.jsonl", [d.model_dump(mode="json") for d in decisions])
    replace_bytes_atomic(out_dir / "case_state.json",
                         json_bytes({"version": state.version, "state": state.snapshot()}))
    return CaseResult(case_id, activation.signals, activation, tuple(decisions),
                      state.snapshot(), state.version)
```

**`tests/unit/test_supervisor.py` güncellemeleri** (Evidence Research artık varsayılan rol):
- `test_trace_records_every_decision_handoff_and_skip`:
  - `[d.agent_id for d in skipped] == ["vision_analysis.v1", "evidence_research.v1"]` (sıra kart sırasıdır);
  - `sup.alternatives == ("evidence_research.v1", "vision_analysis.v1")`;
  - `skipped[0].reason == "gerekli yetenek yok"` korunur.
- `test_static_ablation_runs_every_registered_role`: `len(res.activation.active) == 6`.

**CLI `agent-case` eklemeleri:**
- Seçenekler: `evidence_db: Path | None = None`, `no_judge: bool = False`, `keys_dir: Path | None = None`.
- `ResearchContext(..., evidence=EvidenceStore(evidence_db) if evidence_db else None)`.
- `run_case(..., judge=None if no_judge else Judge(), security=SecurityContext(KeyStore(keys_dir)) if keys_dir else None)`.
- Çıktı JSON'una `"status": result.state.get("status")` eklenir.

- [ ] **Step 4: Run tests and the full suite**

Run: `uv run pytest tests/unit/test_supervisor_gate.py tests/unit/test_supervisor.py -q && uv run pytest -q && uv run ruff check .`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents/supervisor.py src/adapt_vision/interfaces/cli.py tests/unit/test_supervisor.py tests/unit/test_supervisor_gate.py
git commit -m "feat(agents): Supervisor'da Judge kapısı, kanıt rolü ve güvenlik bağlamı (PB-50, PB-49)"
```

---

### Task 5: CAG sanal maliyet adaleti ve belgeler

**Files:**
- Test: `tests/unit/test_cag.py`
- Modify:
  - `docs/decisions/ADR-011-agent-infrastructure.md`: S5A uygulama notu.
  - `docs/scrum/product_backlog.md`: PB-49, PB-50, PB-28, PB-51 → done.

- [ ] **Step 1: Write the test (mevcut davranışı sabitler)**

<!-- file: tests/unit/test_cag.py -->
```python
import json

from pydantic import BaseModel, ConfigDict

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.llm import LLMResponse, ReplayClient
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.domain.agents import LLMUsage
from adapt_vision.execution.budget import BudgetLedger
from tests.fixtures.agents import Scripted
from tests.fixtures.experiments import ROOT

ROUTER = ModelRouter.load(ROOT / "configs" / "agents" / "models_local.json")
MODEL = ROUTER.route("reasoning").models[0]


class Out(BaseModel):
    model_config = ConfigDict(extra="forbid")
    statement: str


def test_cached_response_is_charged_its_virtual_cost(tmp_path):
    """needs §11.4 / ADR-011 §5: önbellek (replay) bütçe avantajı sağlamaz; sanal maliyet düşülür."""
    prompt_dir = tmp_path / "prompts" / "judge.verdict"
    prompt_dir.mkdir(parents=True)
    (prompt_dir / "v1.json").write_text(json.dumps({
        "prompt_id": "judge.verdict", "version": "v1", "role": "judge",
        "system": "Sabit önek.", "user": "Soru: $q"}), encoding="utf-8")
    prompts = PromptRegistry(tmp_path / "prompts")
    reply = LLMResponse('{"statement": "ok"}',
                        LLMUsage(input_tokens=40, output_tokens=6, cache_read_tokens=200),
                        MODEL, "end_turn")
    inner = Scripted({MODEL: [reply]})
    spent = []
    for client in (ReplayClient(tmp_path / "replay", inner), ReplayClient(tmp_path / "replay")):
        ledger = BudgetLedger({"llm_input_tokens": 1e6, "llm_output_tokens": 1e6})
        LLMGateway(client, ROUTER, prompts).call(
            role="judge", tier="reasoning", prompt_id="judge.verdict", variables={"q": "x"},
            schema=Out, trace_id="t", ledger=ledger)
        spent.append((ledger.spent["llm_input_tokens"], ledger.spent["llm_output_tokens"]))
    assert len(inner.calls) == 1 and spent == [(240.0, 6.0), (240.0, 6.0)]
```

- [ ] **Step 2: Run test**

Run: `uv run pytest tests/unit/test_cag.py -q`
Expected: PASS. Davranış S4B1'de kuruldu; test onu sabitler. Önbellek isabetinde de sanal maliyet düşülür.

- [ ] **Step 3: ADR-011 S5A notu**

Not şunları kaydeder:
- **RAG:** yoğun anlamsal gömme yerine TF-IDF kosinüs kullanılır (küçük Türkçe korpus, ek bağımlılık yok). Hibrit erişim BM25 + TF-IDF + RRF'dir. Varsayılan korpus `adapt evidence-index` ile kurulur: protokol, veri kartı ve karar kayıtları.
- **İddia–kanıt denetimi:** sözcükseldir (`min_overlap` 0,2); anlamsal tutarlılık Judge'ın LLM aşamasındadır.
- **Judge:** TAG'de `always` rolüdür, yani her döngüde açık kapıdır. `revise` yeniden planlama döngüsü açmaz, planı düşürür. Bu, "en fazla bir revise döngüsü" kuralının en muhafazakâr hâlidir; yeniden planlama S6'da değerlendirilecek.
- **CAG:**
  - yanıt önbelleği, içerik adresli `ReplayClient`'tır;
  - sabit sistem öneki, sağlayıcı önbelleğine (Anthropic) işaretlenir;
  - yerel modelde KV önek önbelleği ölçülmüş bir ihtiyaç doğmadıkça uygulanmaz;
  - sanal maliyet adaleti `test_cag` ile sabittir.
- **Güvenlik:** vaka başına isteğe bağlıdır (`agent-case --keys-dir`). Ana deneylerde açık koşulur; anahtarlar Drive'da, repo dışında tutulur.

- [ ] **Step 4: Backlog ve commit**

```bash
git add tests/unit/test_cag.py docs/decisions/ADR-011-agent-infrastructure.md docs/scrum/product_backlog.md
git commit -m "test(agents): CAG sanal maliyet adaleti; ADR-011 S5A notu; PB-49/50/28/51 done"
```

---

## Self-Review

| Gereksinim | Task |
|---|---|
| PB-49 Ed25519 kimlik, imzalı mesaj, yetki tokenı, imzalı onay | 1, 4 |
| PB-28 kanıt koleksiyonu, hibrit erişim, claim–evidence, çekimserlik | 2, 3 |
| PB-50 Judge iki aşama, bağımsızlık, kapı geçememe | 3, 4 |
| PB-51 CAG sanal maliyet | 5 |
| needs §12.3 "kanıt doğrulayıcı yok" ablation'ı | 4 (`judge=None`) |

**Tip tutarlılığı:**
- `call_tool(..., token)` → `ToolCall.capability_token` → `TokenVerifier.check(subject=call.caller)`. Token, `subject=card.id` ile verilir.
- `verdict_of(state)` ↔ `Judge` patch'i (`verdicts.verdict`).
