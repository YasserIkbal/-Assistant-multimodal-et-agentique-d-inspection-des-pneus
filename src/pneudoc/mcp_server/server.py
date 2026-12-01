"""Serveur MCP « maintenance / flotte » (démonstration). Lancement : python -m pneudoc.mcp_server.server

Les trois outils exposés ont les signatures de la feuille de route. Le paramètre supplémentaire
`caller_token` est injecté par le CLIENT MCP de l'application (jamais par le modèle) afin que le
serveur contrôle les autorisations à chaque appel.
"""
from __future__ import annotations

import json

from mcp.server.mcpserver import MCPServer

from ..config import Settings, get_settings
from .service import FleetError, FleetService


def _wrap(fn, *a, **kw) -> str:
    try:
        return json.dumps({"ok": True, **fn(*a, **kw)}, ensure_ascii=False)
    except FleetError as e:
        return json.dumps({"ok": False, "error": e.code, "message": e.message}, ensure_ascii=False)


def build_server(service: FleetService) -> MCPServer:
    mcp = MCPServer("pneudoc-fleet")

    @mcp.tool()
    def get_equipment_history(equipment_id: str, caller_token: str = "") -> str:
        """Historique des interventions d'un équipement (ex. VH12-AVG). Autorisation vérifiée côté serveur."""
        return _wrap(service.get_equipment_history, equipment_id, caller_token)

    @mcp.tool()
    def get_open_tickets(equipment_id: str, caller_token: str = "") -> str:
        """Tickets ouverts d'un équipement. Autorisation vérifiée côté serveur."""
        return _wrap(service.get_open_tickets, equipment_id, caller_token)

    @mcp.tool()
    def create_ticket(equipment_id: str, title: str, description: str, approval_token: str, caller_token: str = "") -> str:
        """Crée un ticket UNIQUEMENT avec un jeton d'approbation humaine lié à l'utilisateur et au contenu exact."""
        return _wrap(service.create_ticket, equipment_id, title, description, approval_token, caller_token)

    return mcp


def main() -> None:
    settings: Settings = get_settings()
    settings.ensure_dirs()
    build_server(FleetService(settings)).run(transport="stdio")


if __name__ == "__main__":
    main()
