"""Analyse de photographie : validation de l'image, lecture VLM, calcul de l'âge par le code."""
from __future__ import annotations

import io
from datetime import date

from PIL import Image

from ..schemas import TireReading
from .backends import VLMBackend
from .tire import is_partial_dot, parse_dot, parse_size, tire_age_years

ALLOWED_TAGS = {"normal", "wear_center", "wear_edges", "wear_one_side", "cracks", "bulge", "foreign_object", "cuts"}
MAX_PIXELS = 25_000_000


class ImageRejected(ValueError):
    pass


def validate_image(data: bytes, max_bytes: int) -> None:
    if len(data) > max_bytes:
        raise ImageRejected("image trop volumineuse")
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()
        img = Image.open(io.BytesIO(data))
        if img.format not in ("PNG", "JPEG", "WEBP"):
            raise ImageRejected("format d'image non pris en charge")
        if img.width * img.height > MAX_PIXELS:
            raise ImageRejected("image trop grande (pixels)")
    except ImageRejected:
        raise
    except Exception as exc:
        raise ImageRejected("fichier image invalide") from exc


def analyze_photo(image_bytes: bytes, vlm: VLMBackend, today: date | None = None) -> TireReading:
    raw = vlm.read_tire(image_bytes)
    reading = TireReading(legibility=raw.get("legibility", "unreadable"), notes=list(raw.get("notes", [])))
    reading.condition_tags = [t for t in raw.get("condition_tags", []) if t in ALLOWED_TAGS]
    size = parse_size(raw.get("size_text") or "")
    if size:
        reading.size, reading.load_index, reading.speed_symbol, reading.tire_family = (
            size["size"], size["load_index"], size["speed_symbol"], size["family"])
    dot_text = raw.get("dot_text") or ""
    dot = parse_dot(dot_text)
    if dot:
        reading.dot_code, reading.dot_week, reading.dot_year = dot["dot_code"], dot["week"], dot["year"]
        reading.age_years = tire_age_years(dot["week"], dot["year"], today)
    elif dot_text and is_partial_dot(dot_text):
        reading.dot_code = dot_text.strip().upper()
        reading.notes.append("code DOT partiel : l'âge ne peut pas être déduit")
        if reading.legibility == "clear":
            reading.legibility = "partial"
    if reading.legibility == "clear" and reading.age_years is None and reading.size is None:
        reading.legibility = "partial"
    return reading
