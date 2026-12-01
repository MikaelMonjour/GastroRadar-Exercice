"""Encryption, deterministic HMAC indexing, and payload obfuscation utilities."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import unicodedata
import zlib
from typing import Any

from cryptography.fernet import Fernet


def slugify_city(name: str) -> str:
    """Convert a French city name into a stable URL-safe slug."""
    normalized = unicodedata.normalize("NFKD", name.strip().lower())
    ascii_only = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")
    return slug or "inconnue"


class CryptoBox:
    """Handles Fernet encryption for SQLite cells and HMAC lookup keys."""

    def __init__(self, secret_seed: str) -> None:
        raw_digest = hashlib.sha256(f"fernet::{secret_seed}".encode()).digest()
        fernet_key = base64.urlsafe_b64encode(raw_digest)
        self._fernet = Fernet(fernet_key)
        self._hmac_key = hashlib.sha256(f"hmac::{secret_seed}".encode()).digest()

    def hash_key(self, value: str) -> str:
        """Return a deterministic short HMAC hex token for indexed lookups."""
        return hmac.new(self._hmac_key, value.encode("utf-8"), hashlib.sha256).hexdigest()[:24]

    def encrypt_json(self, payload: dict[str, Any]) -> bytes:
        """Compress and encrypt a JSON-serializable dict for SQLite BLOB storage."""
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        compressed = zlib.compress(raw, level=6)
        return self._fernet.encrypt(compressed)

    def decrypt_json(self, token: bytes) -> dict[str, Any]:
        """Decrypt and decompress a JSON dict stored in SQLite."""
        compressed = self._fernet.decrypt(token)
        raw = zlib.decompress(compressed)
        return json.loads(raw.decode("utf-8"))

    def encrypt_text(self, text: str) -> bytes:
        """Encrypt a short text field for SQLite storage."""
        return self._fernet.encrypt(text.encode("utf-8"))

    def decrypt_text(self, token: bytes) -> str:
        """Decrypt a short text field from SQLite."""
        return self._fernet.decrypt(token).decode("utf-8")


def obfuscate_payload(data: dict[str, Any], nonce: str) -> str:
    """Obfuscate JSON payload using UTF-8 -> XOR(nonce) -> Base64 -> reversed string.

    Used by the undocumented internal API in HARD mode so students must inspect
    the frontend JS loader to reverse the transformation.
    """
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    key = nonce.encode("utf-8") or b"gastro"
    xored = bytes(b ^ key[i % len(key)] for i, b in enumerate(raw))
    b64 = base64.b64encode(xored).decode("ascii")
    return b64[::-1]


def deobfuscate_payload(encoded: str, nonce: str) -> dict[str, Any]:
    """Reverse `obfuscate_payload` (used for testing and verification)."""
    b64 = encoded[::-1]
    xored = base64.b64decode(b64.encode("ascii"))
    key = nonce.encode("utf-8") or b"gastro"
    raw = bytes(b ^ key[i % len(key)] for i, b in enumerate(xored))
    return json.loads(raw.decode("utf-8"))
