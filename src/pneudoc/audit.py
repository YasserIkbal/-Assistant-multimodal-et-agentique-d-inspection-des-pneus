"""Journalisation minimale : métadonnées techniques et événements d'accès, jamais de contenu brut."""
from __future__ import annotations

import json
import time

from .config import Settings

_FORBIDDEN_KEYS = {"question", "answer", "text", "description", "content", "image", "body", "token", "secret"}


def audit(settings: Settings, event: str, user_id: str | None = None, **meta) -> None:
    safe = {k: v for k, v in meta.items() if k.lower() not in _FORBIDDEN_KEYS}
    record = {"ts": round(time.time(), 3), "event": event, "user_id": user_id, **safe}
    try:
        settings.logs_dir.mkdir(parents=True, exist_ok=True)
        with open(settings.logs_dir / "audit.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass  # la journalisation ne doit jamais casser le flux applicatif
