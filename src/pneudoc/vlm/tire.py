"""Lecture déterministe des marquages : code DOT (âge), dimensions, indices. Le calcul de l'âge est fait par le CODE, pas par le modèle."""
from __future__ import annotations

import re
from datetime import date

_DOT_RE = re.compile(r"DOT[\s:\-]*([A-Z0-9]{2,4})?[\s\-]*([A-Z0-9]{2,4})?[\s\-]*(\d{4})\b", re.IGNORECASE)
_DOT_PARTIAL_RE = re.compile(r"DOT[\s:\-]*[A-Z0-9]{2,4}[\s\-]*[A-Z0-9]{0,4}[\s\-]*\d{0,3}[?#*_xX]+", re.IGNORECASE)
_SIZE_RE = re.compile(r"(\d{3})\s*/\s*(\d{2})\s*(?:Z?R|-)\s*(\d{2}(?:[.,]\d)?)\s*C?\s*(\d{2,3})(?:\s*/\s*(\d{3}))?\s*([A-Z])\b")


def parse_dot(text: str) -> dict | None:
    """Retourne {dot_code, week, year} si les 4 derniers chiffres (WWYY) sont lisibles et plausibles, sinon None."""
    if not text:
        return None
    m = _DOT_RE.search(text.replace("O", "0") if False else text)
    if not m:
        return None
    digits = m.group(3)
    week, yy = int(digits[:2]), int(digits[2:])
    if not (1 <= week <= 53):
        return None
    year = 2000 + yy
    if year > date.today().year + 1:
        return None
    return {"dot_code": re.sub(r"\s+", " ", m.group(0)).upper(), "week": week, "year": year}


def is_partial_dot(text: str) -> bool:
    return bool(text) and bool(_DOT_PARTIAL_RE.search(text)) and parse_dot(text) is None


def tire_age_years(week: int, year: int, today: date | None = None) -> float:
    today = today or date.today()
    made = date(year, 1, 1).toordinal() + (week - 1) * 7
    return round((today.toordinal() - made) / 365.25, 1)


_SIZE_B_RE = re.compile(r"(\d{2}[.,]\d)\s*R\s*(\d{2})\s*(\d{2,3})\s*([A-Z]\d?)\b")  # ex. 13.6 R24 140A8 (poids lourd / génie civil)


def parse_size(text: str) -> dict | None:
    m = _SIZE_RE.search(text or "")
    if not m:
        mb = _SIZE_B_RE.search(text or "")
        if not mb:
            return None
        width, rim, load, speed = mb.groups()
        return {"size": f"{width} R{rim} {load}{speed}", "load_index": load, "speed_symbol": speed, "family": "B"}
    width, ratio, rim, load, load2, speed = m.groups()
    load_index = f"{load}/{load2}" if load2 else load
    rim_f = float(rim.replace(",", "."))
    family = "B" if (load2 or rim_f >= 17.5) else "A"
    return {"size": f"{width}/{ratio} R{rim} {load_index}{speed}", "load_index": load_index, "speed_symbol": speed, "family": family}
