"""Schémas Pydantic : sorties structurées, utilisateurs, photographies, tickets."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Status = Literal[
    "answered",
    "needs_clarification",
    "abstain",
    "awaiting_approval",
    "ticket_created",
    "blocked",
]


class Citation(BaseModel):
    document_id: str
    page: int
    element_id: str


class ProposedAction(BaseModel):
    kind: Literal["create_ticket"] = "create_ticket"
    pending_id: str
    equipment_id: str
    title: str
    description: str
    content_hash: str


class StructuredAnswer(BaseModel):
    status: Status
    answer: str
    observations: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    clarification_question: Optional[str] = None
    proposed_action: Optional[ProposedAction] = None
    ticket: Optional[dict] = None
    versions: dict = Field(default_factory=dict)
    budgets: dict = Field(default_factory=dict)


class User(BaseModel):
    user_id: str
    name: str
    groups: list[str]
    sites: list[str] = Field(default_factory=list)
    telegram_id: Optional[int] = None


class TireReading(BaseModel):
    """Résultat de l'analyse d'une photographie (VLM)."""

    legibility: Literal["clear", "partial", "unreadable"] = "unreadable"
    tire_family: Optional[Literal["A", "B"]] = None
    size: Optional[str] = None
    load_index: Optional[str] = None
    speed_symbol: Optional[str] = None
    dot_code: Optional[str] = None
    dot_week: Optional[int] = None
    dot_year: Optional[int] = None
    age_years: Optional[float] = None
    condition_tags: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class TicketDraft(BaseModel):
    equipment_id: str
    title: str
    description: str
