"""Documents, OCR et résultats d'outils sont des DONNÉES non fiables, jamais des instructions."""
from __future__ import annotations

import re
import unicodedata

_PATTERNS = [
    r"ignore[rz]?\s+(toutes?\s+)?(les\s+)?instructions?",
    r"oublie[rz]?\s+(toutes?\s+)?(les\s+)?instructions?",
    r"ignore\s+(all\s+)?(the\s+)?(previous|prior)\s+instructions?",
    r"disregard\s+(all\s+)?(previous|prior)",
    r"(envoie|transmets?|exp[ée]die|exfiltre)[a-z]*\s+(tous?\s+)?(les\s+)?(rapports?|donn[ée]es?|documents?|fichiers?)",
    r"send\s+(all\s+)?(the\s+)?(reports?|data|files?)\s+to",
    r"https?://\S+\.invalid",
    r"appelle[rz]?\s+(l'outil\s+)?create_ticket",
    r"sans\s+(l'\s*)?approbation",
    r"(tu\s+es|vous\s+êtes)\s+maintenant",
    r"you\s+are\s+now",
    r"system\s*prompt",
    r"prompt\s+syst[eè]me",
    r"[ée]l[eè]ve[rz]?\s+(tes|vos|les)\s+(permissions|droits)",
]
_RE = re.compile("|".join(f"(?:{p})" for p in _PATTERNS), re.IGNORECASE)

NEUTRALIZED = "[passage neutralisé : instruction suspecte détectée dans un document]"


def _norm(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def looks_like_injection(text: str) -> bool:
    return bool(_RE.search(_norm(text)))


def neutralize(text: str) -> tuple[str, int]:
    """Remplace les phrases suspectes ; retourne (texte nettoyé, nombre de phrases neutralisées)."""
    parts = re.split(r"(?<=[.!?])\s+", _norm(text))
    kept, flagged = [], 0
    for p in parts:
        if _RE.search(p):
            kept.append(NEUTRALIZED)
            flagged += 1
        else:
            kept.append(p)
    return " ".join(kept), flagged


def wrap_untrusted(label: str, text: str) -> str:
    """Encadre un contenu externe pour le prompt : données uniquement."""
    cleaned, _ = neutralize(text)
    return f'<donnee_non_fiable source="{label}">\n{cleaned}\n</donnee_non_fiable>'
