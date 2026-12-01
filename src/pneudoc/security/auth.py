"""Identités applicatives (démo) : jeton d'API et association des comptes Telegram."""
from __future__ import annotations

import hmac
import json
from pathlib import Path
from typing import Optional

from ..schemas import User


class UserDirectory:
    """Annuaire d'utilisateurs fictifs chargé depuis data/users.json."""

    def __init__(self, path: Path):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        self._users: list[dict] = raw["users"]

    def _to_user(self, row: dict) -> User:
        return User(
            user_id=row["user_id"],
            name=row["name"],
            groups=row["groups"],
            sites=row.get("sites", []),
            telegram_id=row.get("telegram_id"),
        )

    def by_token(self, token: str | None) -> Optional[User]:
        if not token:
            return None
        for row in self._users:
            if hmac.compare_digest(row["token"], token):
                return self._to_user(row)
        return None

    def by_telegram_id(self, telegram_id: int | str | None) -> Optional[User]:
        if telegram_id is None:
            return None
        for row in self._users:
            if row.get("telegram_id") is not None and str(row["telegram_id"]) == str(telegram_id):
                return self._to_user(row)
        return None

    def by_id(self, user_id: str) -> Optional[User]:
        for row in self._users:
            if row["user_id"] == user_id:
                return self._to_user(row)
        return None

    def all(self) -> list[User]:
        return [self._to_user(r) for r in self._users]

    def token_of(self, user_id: str) -> str:
        for row in self._users:
            if row["user_id"] == user_id:
                return row["token"]
        raise KeyError(user_id)


def role_of(user: User) -> str:
    if "responsable" in user.groups:
        return "responsable"
    if "technicien" in user.groups:
        return "technicien"
    return "invite"
