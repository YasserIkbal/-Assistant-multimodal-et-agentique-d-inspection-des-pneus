"""Vérification des citations : une référence doit exister dans les passages récupérés ET soutenir l'affirmation."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..retrieval.bm25 import tokenize

_NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


@dataclass
class VerifyResult:
    valid_ids: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return bool(self.valid_ids) and not self.issues


def verify_answer(answer: str, citation_ids: list[str], passages: dict[str, str], extra_text: str = "",
                  min_support: float = 0.30) -> VerifyResult:
    """passages : element_id -> texte réellement récupéré. extra_text : faits issus de la photo (non citables mais autorisés)."""
    res = VerifyResult()
    for cid in citation_ids:
        if cid in passages:
            res.valid_ids.append(cid)
        else:
            res.issues.append(f"citation inexistante : {cid}")
    if not res.valid_ids:
        res.issues.append("aucune citation valide")
        return res
    cited_text = " ".join(passages[c] for c in res.valid_ids) + " " + extra_text
    cited_numbers = set(n.replace(",", ".") for n in _NUM_RE.findall(cited_text))
    for n in _NUM_RE.findall(answer):
        if n.replace(",", ".") not in cited_numbers:
            res.issues.append(f"nombre non soutenu par les sources : {n}")
    at = set(tokenize(answer))
    if at and len(at & set(tokenize(cited_text))) / len(at) < min_support:
        res.issues.append("réponse insuffisamment soutenue par les passages cités")
    return res
