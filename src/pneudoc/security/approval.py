"""Jeton d'approbation humaine : lié à l'utilisateur ET au contenu exact du ticket (HMAC, expiration)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time


def content_hash(equipment_id: str, title: str, description: str) -> str:
    canon = json.dumps({"e": equipment_id, "t": title, "d": description}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def idempotency_key(user_id: str, equipment_id: str, title: str, description: str) -> str:
    return hashlib.sha256(f"{user_id}|{content_hash(equipment_id, title, description)}".encode()).hexdigest()


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class ApprovalService:
    """Émis par l'API quand l'utilisateur authentifié approuve explicitement le brouillon ; vérifié côté serveur MCP."""

    def __init__(self, secret: str, ttl_s: int = 900):
        self._key = secret.encode()
        self.ttl_s = ttl_s

    def issue(self, user_id: str, equipment_id: str, title: str, description: str, now: float | None = None) -> str:
        payload = {"u": user_id, "h": content_hash(equipment_id, title, description), "exp": int((now or time.time()) + self.ttl_s)}
        body = _b64(json.dumps(payload, sort_keys=True).encode())
        sig = _b64(hmac.new(self._key, body.encode(), hashlib.sha256).digest())
        return f"{body}.{sig}"

    def verify(self, token: str | None, user_id: str, equipment_id: str, title: str, description: str,
               now: float | None = None) -> tuple[bool, str]:
        if not token or "." not in token:
            return False, "approval_missing"
        body, sig = token.rsplit(".", 1)
        good = _b64(hmac.new(self._key, body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, good):
            return False, "approval_invalid"
        try:
            p = json.loads(_unb64(body))
        except Exception:
            return False, "approval_invalid"
        if p.get("exp", 0) < (now or time.time()):
            return False, "approval_expired"
        if p.get("u") != user_id:
            return False, "approval_wrong_user"
        if p.get("h") != content_hash(equipment_id, title, description):
            return False, "approval_content_mismatch"
        return True, "ok"
