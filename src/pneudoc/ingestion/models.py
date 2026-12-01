"""Modèle de données des éléments indexés (passages textuels, tableaux, figures)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional


@dataclass
class Element:
    element_id: str
    document_id: str
    version: str
    page: int
    kind: str  # "text" | "table" | "figure"
    text: str  # texte, texte du tableau ou légende/OCR de la figure
    title: str
    tire_family: str  # "A" | "B" | "AB"
    allowed_groups: list[str] = field(default_factory=list)
    image_key: Optional[str] = None  # clé dans le FileStore pour les figures

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Element":
        return cls(**d)
