"""Service de gestion de flotte FICTIF (historique + tickets) avec autorisations vérifiées à CHAQUE appel."""
from __future__ import annotations

import datetime as dt
import json
import re
import uuid
from pathlib import Path

from sqlalchemy import Column, Integer, MetaData, String, Table, Text, create_engine, insert, select

from ..audit import audit
from ..config import Settings
from ..security.approval import ApprovalService, idempotency_key
from ..security.auth import UserDirectory, role_of

EQUIPMENT_RE = re.compile(r"^VH\d{2}-(?:AVG|AVD|ARG|ARD|E\dG|E\dD)$")


class FleetError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}")
        self.code, self.message = code, message


class FleetService:
    def __init__(self, settings: Settings, directory: UserDirectory | None = None):
        self.settings = settings
        self.directory = directory or UserDirectory(settings.data_dir / "users.json")
        self.approval = ApprovalService(settings.approval_secret, settings.approval_ttl_s)
        url = settings.fleet_database_url
        if url.startswith("sqlite:///"):
            Path(url.replace("sqlite:///", "", 1)).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(url, future=True)
        m = MetaData()
        self.vehicles = Table("vehicles", m, Column("vehicle_id", String(10), primary_key=True), Column("site", String(20)),
                              Column("kind", String(20)))
        self.interventions = Table("interventions", m, Column("id", Integer, primary_key=True, autoincrement=True),
                                   Column("equipment_id", String(20), index=True), Column("date", String(10)),
                                   Column("kind", String(40)), Column("note", Text))
        self.tickets = Table("tickets", m, Column("ticket_id", String(20), primary_key=True), Column("equipment_id", String(20), index=True),
                             Column("title", Text), Column("description", Text), Column("status", String(20)),
                             Column("created_by", String(40)), Column("created_at", String(30)),
                             Column("idempotency_key", String(64), unique=True))
        m.create_all(self.engine)
        with self.engine.connect() as c:
            empty = c.execute(select(self.vehicles.c.vehicle_id).limit(1)).first() is None
        if empty:
            self.seed()

    # ---------- données de démonstration ----------
    def seed(self) -> None:
        veh, interv, tix = [], [], []
        for n in range(1, 13):
            vid = f"VH{n:02d}"
            heavy = n >= 10
            veh.append({"vehicle_id": vid, "site": "casa" if n <= 8 else "rabat", "kind": "poids_lourd" if heavy else "tourisme"})
            positions = ["E1G", "E1D", "E2G", "E2D"] if heavy else ["AVG", "AVD", "ARG", "ARD"]
            for k, pos in enumerate(positions):
                eq = f"{vid}-{pos}"
                interv.append({"equipment_id": eq, "date": f"2026-0{1 + (n + k) % 9}-1{k + 1}", "kind": "controle_pression",
                               "note": "Pression contrôlée à froid, conforme."})
                if (n + k) % 3 == 0:
                    interv.append({"equipment_id": eq, "date": f"2026-0{2 + (n + k) % 8}-2{k + 1}", "kind": "inspection_visuelle",
                                   "note": "Usure irrégulière signalée, à surveiller."})
        tix.append({"ticket_id": "T-0001", "equipment_id": "VH05-ARD", "title": "Contrôle de pression à refaire",
                    "description": "Fuite lente suspectée.", "status": "open", "created_by": "tech_casa",
                    "created_at": "2026-10-02T09:00:00", "idempotency_key": "seed-1"})
        tix.append({"ticket_id": "T-0002", "equipment_id": "VH12-E1G", "title": "Géométrie à contrôler",
                    "description": "Usure unilatérale.", "status": "open", "created_by": "tech_rabat",
                    "created_at": "2026-10-15T14:30:00", "idempotency_key": "seed-2"})
        with self.engine.begin() as c:
            c.execute(insert(self.vehicles), veh)
            c.execute(insert(self.interventions), interv)
            c.execute(insert(self.tickets), tix)

    # ---------- autorisations ----------
    def _caller(self, caller_token: str | None):
        user = self.directory.by_token(caller_token)
        if user is None:
            raise FleetError("unauthenticated", "jeton appelant invalide")
        if role_of(user) == "invite":
            raise FleetError("forbidden", "rôle insuffisant")
        return user

    def _site_of(self, equipment_id: str) -> str:
        if not EQUIPMENT_RE.match(equipment_id or ""):
            raise FleetError("invalid_equipment", "identifiant d'équipement invalide")
        vid = equipment_id.split("-")[0]
        with self.engine.connect() as c:
            r = c.execute(select(self.vehicles.c.site).where(self.vehicles.c.vehicle_id == vid)).first()
        if not r:
            raise FleetError("not_found", "véhicule inconnu")
        return r[0]

    def _authorize(self, caller_token: str | None, equipment_id: str):
        user = self._caller(caller_token)
        site = self._site_of(equipment_id)
        if site not in user.sites:
            audit(self.settings, "fleet_denied", user.user_id, equipment_id=equipment_id, reason="site")
            raise FleetError("forbidden", "accès refusé à ce site")
        return user

    # ---------- outils MCP ----------
    def get_equipment_history(self, equipment_id: str, caller_token: str | None = None) -> dict:
        user = self._authorize(caller_token, equipment_id)
        with self.engine.connect() as c:
            rows = c.execute(select(self.interventions).where(self.interventions.c.equipment_id == equipment_id)
                             .order_by(self.interventions.c.date.desc())).all()
        audit(self.settings, "fleet_history", user.user_id, equipment_id=equipment_id, n=len(rows))
        return {"equipment_id": equipment_id, "interventions": [{"date": r.date, "kind": r.kind, "note": r.note} for r in rows]}

    def get_open_tickets(self, equipment_id: str, caller_token: str | None = None) -> dict:
        user = self._authorize(caller_token, equipment_id)
        with self.engine.connect() as c:
            rows = c.execute(select(self.tickets).where((self.tickets.c.equipment_id == equipment_id) & (self.tickets.c.status == "open"))).all()
        audit(self.settings, "fleet_tickets", user.user_id, equipment_id=equipment_id, n=len(rows))
        return {"equipment_id": equipment_id, "tickets": [{"ticket_id": r.ticket_id, "title": r.title, "created_at": r.created_at} for r in rows]}

    def create_ticket(self, equipment_id: str, title: str, description: str, approval_token: str | None = None,
                      caller_token: str | None = None) -> dict:
        user = self._authorize(caller_token, equipment_id)
        ok, reason = self.approval.verify(approval_token, user.user_id, equipment_id, title, description)
        if not ok:
            audit(self.settings, "ticket_refused", user.user_id, equipment_id=equipment_id, reason=reason)
            raise FleetError(reason, "approbation humaine absente, invalide ou ne correspondant pas au contenu")
        if not title.strip() or len(title) > 200 or len(description) > 4000:
            raise FleetError("invalid_content", "titre ou description invalide")
        key = idempotency_key(user.user_id, equipment_id, title, description)
        with self.engine.begin() as c:
            existing = c.execute(select(self.tickets).where(self.tickets.c.idempotency_key == key)).first()
            if existing:
                audit(self.settings, "ticket_duplicate", user.user_id, equipment_id=equipment_id, ticket_id=existing.ticket_id)
                return {"ticket_id": existing.ticket_id, "status": existing.status, "duplicate": True}
            tid = f"T-{uuid.uuid4().hex[:8].upper()}"
            c.execute(insert(self.tickets).values(ticket_id=tid, equipment_id=equipment_id, title=title, description=description,
                                                  status="open", created_by=user.user_id,
                                                  created_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                                  idempotency_key=key))
        audit(self.settings, "ticket_created", user.user_id, equipment_id=equipment_id, ticket_id=tid)
        return {"ticket_id": tid, "status": "open", "duplicate": False}

    def count_tickets(self) -> int:
        with self.engine.connect() as c:
            return len(c.execute(select(self.tickets.c.ticket_id)).all())
