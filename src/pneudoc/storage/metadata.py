"""Métadonnées documentaires (SQLAlchemy Core : SQLite par défaut, PostgreSQL via DATABASE_URL)."""
from __future__ import annotations

import json
from typing import Optional

from sqlalchemy import Column, Integer, MetaData, String, Table, Text, create_engine, delete, func, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.engine import Engine

from ..ingestion.models import Element


class MetadataStore:
    def __init__(self, database_url: str):
        if database_url.startswith("sqlite:///"):
            from pathlib import Path

            Path(database_url.replace("sqlite:///", "", 1)).parent.mkdir(parents=True, exist_ok=True)
        self.engine: Engine = create_engine(database_url, future=True)
        self.meta = MetaData()
        self.documents = Table("documents", self.meta,
                               Column("document_id", String(200), primary_key=True), Column("title", Text), Column("family", String(4)),
                               Column("version", String(20)), Column("allowed_groups", Text), Column("file_key", Text))
        self.elements = Table("elements", self.meta,
                              Column("element_id", String(300), primary_key=True), Column("document_id", String(200), index=True),
                              Column("version", String(20)), Column("page", Integer), Column("kind", String(20)),
                              Column("tire_family", String(4)), Column("allowed_groups", Text), Column("title", Text),
                              Column("text", Text), Column("image_key", Text))
        self.meta.create_all(self.engine)

    def clear(self) -> None:
        with self.engine.begin() as c:
            c.execute(delete(self.elements))
            c.execute(delete(self.documents))

    def _upsert(self, conn, table, pk: str, rows: list[dict]) -> None:
        dialect = self.engine.dialect.name
        if dialect == "postgresql":
            stmt = postgresql.insert(table).values(rows)
        else:
            stmt = sqlite.insert(table).values(rows)
        update = {c.name: stmt.excluded[c.name] for c in table.columns if c.name != pk}
        conn.execute(stmt.on_conflict_do_update(index_elements=[pk], set_=update))

    def upsert_document(self, meta: dict) -> None:
        row = {"document_id": meta["document_id"], "title": meta["title"], "family": meta["family"], "version": meta["version"],
               "allowed_groups": json.dumps(meta["allowed_groups"]), "file_key": meta.get("file_key")}
        with self.engine.begin() as c:
            self._upsert(c, self.documents, "document_id", [row])

    def upsert_elements(self, elements: list[Element]) -> None:
        if not elements:
            return
        rows = [{**e.to_dict(), "allowed_groups": json.dumps(e.allowed_groups)} for e in elements]
        with self.engine.begin() as c:
            self._upsert(c, self.elements, "element_id", rows)

    @staticmethod
    def _row_to_element(r) -> Element:
        d = dict(r._mapping)
        d["allowed_groups"] = json.loads(d["allowed_groups"])
        return Element.from_dict(d)

    def get_element(self, element_id: str) -> Optional[Element]:
        with self.engine.connect() as c:
            r = c.execute(select(self.elements).where(self.elements.c.element_id == element_id)).first()
        return self._row_to_element(r) if r else None

    def list_elements(self) -> list[Element]:
        with self.engine.connect() as c:
            rows = c.execute(select(self.elements).order_by(self.elements.c.element_id)).all()
        return [self._row_to_element(r) for r in rows]

    def get_document(self, document_id: str) -> Optional[dict]:
        with self.engine.connect() as c:
            r = c.execute(select(self.documents).where(self.documents.c.document_id == document_id)).first()
        if not r:
            return None
        d = dict(r._mapping)
        d["allowed_groups"] = json.loads(d["allowed_groups"])
        return d

    def count_elements(self) -> int:
        with self.engine.connect() as c:
            return c.execute(select(func.count()).select_from(self.elements)).scalar_one()

    def count_documents(self) -> int:
        with self.engine.connect() as c:
            return c.execute(select(func.count()).select_from(self.documents)).scalar_one()
