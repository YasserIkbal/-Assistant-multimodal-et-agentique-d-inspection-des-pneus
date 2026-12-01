"""Seuils de la politique de flotte LUS dans les passages récupérés (jamais codés en dur dans le programme)."""
from __future__ import annotations

import re
from dataclasses import dataclass

_REVIEW = re.compile(r"[ÂA]ge de revue\s*:\s*(\d+)\s*ans", re.IGNORECASE)
_REPLACE = re.compile(r"[ÂA]ge de remplacement\s*:\s*(\d+)\s*ans", re.IGNORECASE)
_TREAD = re.compile(r"alerte\s+à\s+(\d+(?:,\d+)?)\s*mm.*?remplacement\s+à\s+(\d+(?:,\d+)?)\s*mm", re.IGNORECASE | re.DOTALL)


@dataclass
class AgePolicy:
    review: int
    replace: int
    element_id: str
    contradictory: bool = False


def extract_age_policy(passages: list, family: str | None) -> AgePolicy | None:
    """passages : objets avec .element_id, .text, .family. Retourne None si aucune source ; contradictory=True si les valeurs divergent."""
    found: list[AgePolicy] = []
    for p in passages:
        r, rp = _REVIEW.search(p.text), _REPLACE.search(p.text)
        if r and rp and (family is None or p.family in (family, "AB")):
            found.append(AgePolicy(int(r.group(1)), int(rp.group(1)), p.element_id))
    if not found:
        return None
    first = found[0]
    if any((f.review, f.replace) != (first.review, first.replace) for f in found):
        first.contradictory = True
    return first


def extract_tread_policy(passages: list, family: str | None) -> tuple[str, str, str] | None:
    for p in passages:
        m = _TREAD.search(p.text)
        if m and (family is None or p.family in (family, "AB")):
            return m.group(1), m.group(2), p.element_id
    return None
