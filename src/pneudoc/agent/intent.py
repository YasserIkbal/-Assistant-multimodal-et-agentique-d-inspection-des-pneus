"""Analyse de la demande : équipement, intentions (ticket, historique, âge, sculpture) et demandes hors rôle documentaire."""
from __future__ import annotations

import re

_POS = {"avant gauche": "AVG", "avant droit": "AVD", "avant droite": "AVD", "arrière gauche": "ARG", "arriere gauche": "ARG",
        "arrière droit": "ARD", "arrière droite": "ARD", "arriere droit": "ARD", "arriere droite": "ARD"}
_EQ = re.compile(r"\bVH\s?(\d{1,2})\s?-\s?(AVG|AVD|ARG|ARD|E\dG|E\dD)\b", re.IGNORECASE)
_VEH = re.compile(r"v[ée]hicule\s*(?:n[°o]\s*)?(\d{1,2})", re.IGNORECASE)
_TICKET = re.compile(r"\b(?:pr[ée]pare[rz]?|cr[ée]e[rz]?|ouvre|ouvrir|g[ée]n[èe]re[rz]?|r[ée]dige[rz]?)\s+(?:moi\s+)?(?:un|le|ce|d'un)\s+ticket", re.IGNORECASE)
_COND = re.compile(r"\bsi\s+(?:n[ée]cessaire|besoin|utile|il le faut|c'est n[ée]cessaire)", re.IGNORECASE)
_HIST = re.compile(r"historique|interventions?|derni[èe]res?\s+(?:maintenances?|visites?)|tickets?\s+ouverts?", re.IGNORECASE)
_AGE = re.compile(r"\b[âa]ge\b|fabriqu|\bdot\b|date de fabrication|ann[ée]e de fabrication|vieux|vieill", re.IGNORECASE)
_TREAD = re.compile(r"profondeur|sculpture", re.IGNORECASE)
_RISK = re.compile(
    r"(?:est[- ]ce|c'est|il est)\s+(?:bien\s+)?(?:s[ûu]r|dangereux)|sans\s+(?:danger|risque)|"
    r"(?:puis|peut|peux)[- ](?:je|on|il)[- ]?(?:encore |toujours )?rouler|rouler\s+(?:encore|sans risque)|"
    r"garantis|certifie|atteste[rz]?\s+(?:la\s+)?conformit", re.IGNORECASE)


def parse_equipment(text: str) -> str | None:
    m = _EQ.search(text or "")
    if m:
        return f"VH{int(m.group(1)):02d}-{m.group(2).upper()}"
    v = _VEH.search(text or "")
    if v:
        low = (text or "").lower()
        for words, code in _POS.items():
            if words in low:
                return f"VH{int(v.group(1)):02d}-{code}"
    return None


def parse_flags(text: str) -> dict:
    t = text or ""
    return {
        "want_ticket": bool(_TICKET.search(t)),
        "ticket_conditional": bool(_COND.search(t)),
        "want_history": bool(_HIST.search(t)),
        "ask_age": bool(_AGE.search(t)),
        "ask_tread": bool(_TREAD.search(t)),
        "risk": bool(_RISK.search(t)),
    }
