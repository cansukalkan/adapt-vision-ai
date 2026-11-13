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
