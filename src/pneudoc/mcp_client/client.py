"""Client MCP de l'application : injecte le jeton appelant et applique le budget d'appels."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Protocol

from mcp import StdioServerParameters
from mcp.client import Client

from ..config import Settings
from ..mcp_server.service import FleetError, FleetService


class FleetClient(Protocol):
    def get_equipment_history(self, equipment_id: str) -> dict: ...
    def get_open_tickets(self, equipment_id: str) -> dict: ...
    def create_ticket(self, equipment_id: str, title: str, description: str, approval_token: str) -> dict: ...


class DirectFleetClient:
    """Appels en processus (tests, mode par défaut) : même service, mêmes contrôles d'autorisation."""

    def __init__(self, service: FleetService, caller_token: str):
        self.service, self.caller_token = service, caller_token

    def get_equipment_history(self, equipment_id):
        return self.service.get_equipment_history(equipment_id, self.caller_token)

    def get_open_tickets(self, equipment_id):
        return self.service.get_open_tickets(equipment_id, self.caller_token)

    def create_ticket(self, equipment_id, title, description, approval_token):
        return self.service.create_ticket(equipment_id, title, description, approval_token, self.caller_token)


class McpFleetClient:
    """Client MCP réel : sous-processus stdio (python -m pneudoc.mcp_server.server) ou serveur MCPServer en mémoire."""

    def __init__(self, caller_token: str, server=None, env: dict | None = None):
        self.caller_token = caller_token
        if server is None:
            server = StdioServerParameters(command=sys.executable, args=["-m", "pneudoc.mcp_server.server"],
                                           env={**os.environ, **(env or {})})
        self.server = server

    def _call(self, tool: str, args: dict) -> dict:
        async def run():
            async with Client(self.server) as client:
                res = await client.call_tool(tool, {**args, "caller_token": self.caller_token})
                text = next((c.text for c in res.content if getattr(c, "text", None)), "{}")
                return json.loads(text)

        data = asyncio.run(run())
        if not data.get("ok"):
            raise FleetError(data.get("error", "mcp_error"), data.get("message", ""))
        data.pop("ok", None)
        return data

    def get_equipment_history(self, equipment_id):
        return self._call("get_equipment_history", {"equipment_id": equipment_id})

    def get_open_tickets(self, equipment_id):
        return self._call("get_open_tickets", {"equipment_id": equipment_id})

    def create_ticket(self, equipment_id, title, description, approval_token):
        return self._call("create_ticket", {"equipment_id": equipment_id, "title": title, "description": description,
                                            "approval_token": approval_token})


def make_fleet_client(settings: Settings, service: FleetService | None, caller_token: str) -> FleetClient:
    if settings.mcp_mode == "stdio":
        src_path = str(Path(__file__).resolve().parents[3] / "src")
        existing = os.environ.get("PYTHONPATH", "")
        merged = f"{src_path}{os.pathsep}{existing}" if existing else src_path
        env = {"PNEUDOC_DATA_DIR": str(settings.data_dir), "APPROVAL_SECRET": settings.approval_secret,
               "FLEET_DATABASE_URL": settings.fleet_database_url, "PNEUDOC_HOME": str(settings.home),
               "PYTHONPATH": merged}
        return McpFleetClient(caller_token, env=env)
    assert service is not None
    return DirectFleetClient(service, caller_token)
