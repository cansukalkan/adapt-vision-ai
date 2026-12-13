"""Ajan kimliği ve imzalı mesajlar (DEC-011 §7).

Her ajan rolünün bir Ed25519 anahtar çifti vardır:

- Özel anahtarlar ``secrets/agent_keys/<rol>.pem`` dosyalarındadır (git dışında,
  ``adapt keys init`` üretir). Açık anahtarlar ``public_keys.json``'da durur; ajan kartları
  parmak izini buradan gösterir.
- Mesaj gönderildiği anda göndericinin anahtarıyla imzalanır. İmza, ``signature`` alanı hariç
  mesajın **kanonik JSON**'u üzerindedir (sıralı anahtarlar, boşluksuz, UTF-8).
- Şema Kapısı imzayı, mesaj gönderildiği haliyle ve düzeltme denemesinden ÖNCE doğrular.
  İmzasız, bilinmeyen anahtarlı ya da değiştirilmiş mesaj reddedilir.
- Hakem (Judge) saklanan mesajların imzasını sonradan yeniden doğrular. Böylece veri tabanında
  sonradan yapılan değişiklik de yakalanır.

Sınır: 28 rol tek worker sürecinde çalışır; kimlik ayrımı mantıksaldır. İmza, gönderimden
sonra (veri tabanında ya da yolda) yapılan değişikliği ve yanlış rol adına yazılmış mesajı yakalar.
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from adapt_vision.config import PROJECT_ROOT

ALGORITHM = "Ed25519"
DEFAULT_KEYS_DIR = PROJECT_ROOT / "secrets" / "agent_keys"
PUBLIC_FILE = "public_keys.json"


def canonical(body: dict[str, Any]) -> bytes:
    unsigned = {k: v for k, v in body.items() if k != "signature"}
    return json.dumps(unsigned, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def fingerprint(public_raw: bytes) -> str:
    return "ed25519:" + hashlib.sha256(public_raw).hexdigest()[:16]


def _raw_public(key: Ed25519PublicKey) -> bytes:
    return key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


@dataclass
class Verification:
    ok: bool
    note: str
    key_id: str | None = None


class KeyStore:
    def __init__(self, keys_dir: Path = DEFAULT_KEYS_DIR):
        self.keys_dir = Path(keys_dir)
        self._private: dict[str, Ed25519PrivateKey] = {}
        self._public: dict[str, dict[str, Any]] | None = None

    # ---- anahtar yönetimi ----------------------------------------------------------------

    @property
    def public_file(self) -> Path:
        return self.keys_dir / PUBLIC_FILE

    def public_keys(self) -> dict[str, dict[str, Any]]:
        if self._public is None:
            self._public = (json.loads(self.public_file.read_text(encoding="utf-8"))["keys"]
                            if self.public_file.is_file() else {})
        return self._public

    def _write_public(self) -> None:
        self.keys_dir.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": "1.0", "algorithm": ALGORITHM,
                   "note": "Ajan rollerinin açık anahtarları (DEC-011 §7). Özel anahtarlar bu "
                           "klasörde, git dışında durur.", "keys": self.public_keys()}
        tmp = self.public_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.public_file)

    def _create(self, role: str) -> None:
        key = Ed25519PrivateKey.generate()
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
        self.keys_dir.mkdir(parents=True, exist_ok=True)
        (self.keys_dir / f"{role}.pem").write_bytes(pem)
        raw = _raw_public(key.public_key())
        previous = self.public_keys().get(role)
        self.public_keys()[role] = {
            "key_id": fingerprint(raw), "public_key": base64.b64encode(raw).decode(),
            "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "retired": ([*previous.get("retired", []), previous["key_id"]] if previous else []),
        }
        self._private[role] = key

    def ensure(self, roles) -> list[str]:
        """Eksik rol anahtarlarını üretir; var olanlara dokunmaz. Dönüş: yeni üretilen roller."""
        created = [r for r in sorted(set(roles))
                   if not (self.keys_dir / f"{r}.pem").is_file() or r not in self.public_keys()]
        for role in created:
            self._create(role)
        if created:
            self._write_public()
        return created

    def rotate(self, role: str) -> str:
        """Yeni anahtar üretir; eski anahtarın kimliği ``retired`` listesine geçer."""
        self._private.pop(role, None)
        self._create(role)
        self._write_public()
        return self.public_keys()[role]["key_id"]

    def _private_key(self, role: str) -> Ed25519PrivateKey:
        if role not in self._private:
            path = self.keys_dir / f"{role}.pem"
            if not path.is_file():
                raise KeyError(f"{role}: özel anahtar yok ('adapt keys init')")
            self._private[role] = serialization.load_pem_private_key(path.read_bytes(), None)
        return self._private[role]

    # ---- imza ----------------------------------------------------------------------------

    def sign(self, role: str, body: dict[str, Any]) -> dict[str, Any]:
        key = self._private_key(role)
        value = key.sign(canonical(body))
        return {**body, "signature": {"alg": ALGORITHM,
                                      "key_id": self.public_keys()[role]["key_id"],
                                      "value": base64.b64encode(value).decode()}}

    def verify(self, body: dict[str, Any]) -> Verification:
        signature = body.get("signature")
        role = body.get("role")
        if not isinstance(signature, dict) or not signature.get("value"):
            return Verification(False, "imza yok")
        known = self.public_keys().get(role or "")
        if known is None:
            return Verification(False, f"{role}: kayıtlı açık anahtar yok")
        if signature.get("alg") != ALGORITHM or signature.get("key_id") != known["key_id"]:
            return Verification(False, f"{role}: imza anahtarı rolün güncel anahtarı değil "
                                f"({signature.get('key_id')})")
        public = Ed25519PublicKey.from_public_bytes(base64.b64decode(known["public_key"]))
        try:
            public.verify(base64.b64decode(signature["value"]), canonical(body))
        except (InvalidSignature, ValueError):
            return Verification(False, f"{role}: imza geçersiz (mesaj imzadan sonra değişmiş)",
                                known["key_id"])
        return Verification(True, f"{role}: imza doğrulandı", known["key_id"])
