"""Logique du bot (indépendante de Telegram, donc testable) : commandes -> appels à l'API ; permissions vérifiées CÔTÉ SERVEUR."""
from __future__ import annotations

import httpx

HELP = ("Commandes : /ask <question> - /analyze (envoyez une photo avec une légende) - /history <VH12-AVG> - /tickets <VH12-AVG> - "
        "/create_ticket <demande, ex. pour VH12-AVG> - /approve - /cancel")


def format_answer(res: dict) -> str:
    lines = [res.get("answer", "")]
    if res.get("clarification_question"):
        lines.append(f"Question : {res['clarification_question']}")
    if res.get("observations"):
        lines.append("Observations :\n" + "\n".join(f"- {o}" for o in res["observations"]))
    if res.get("uncertainties"):
        lines.append("Incertitudes :\n" + "\n".join(f"- {u}" for u in res["uncertainties"]))
    if res.get("citations"):
        lines.append("Sources : " + ", ".join(f"{c['document_id']} p.{c['page']}" for c in res["citations"][:5]))
    pa = res.get("proposed_action")
    if pa:
        lines.append(f"\nBrouillon de ticket :\n{pa['title']}\n{pa['description']}\n\nEnvoyez /approve pour créer ce ticket exact, ou /cancel.")
    return "\n".join(l for l in lines if l)


class BotLogic:
    """api : httpx.Client déjà configuré (base_url + en-tête X-Bot-Key). Les droits de l'utilisateur sont décidés par l'API."""

    def __init__(self, api: httpx.Client):
        self.api = api
        self.pending: dict[int, dict] = {}  # telegram_id -> brouillon en attente

    def _h(self, tg_id: int) -> dict:
        return {"X-Telegram-Id": str(tg_id)}

    def _call(self, method: str, url: str, tg_id: int, **kw) -> tuple[int, dict]:
        r = self.api.request(method, url, headers=self._h(tg_id), **kw)
        try:
            data = r.json()
        except Exception:
            data = {"detail": r.text}
        return r.status_code, data

    def _show(self, code: int, data: dict, tg_id: int) -> str:
        if code == 401:
            return "Votre compte Telegram n'est associé à aucune identité autorisée."
        if code == 429:
            return "Trop de requêtes : réessayez plus tard."
        if code >= 400:
            return f"Erreur {code} : {data.get('detail', 'requête refusée')}"
        if data.get("proposed_action"):
            self.pending[tg_id] = data["proposed_action"]
        return format_answer(data)

    def handle(self, tg_id: int, command: str, args: str = "", photo: bytes | None = None) -> str:
        command = command.lower().lstrip("/")
        if command in ("start", "help"):
            return "PneuDoc - aide documentaire pour l'inspection des pneus (aucun avis de sécurité).\n" + HELP
        if command == "ask":
            return self._show(*self._call("POST", "/ask", tg_id, json={"question": args}), tg_id)
        if command == "analyze":
            if not photo:
                return "Envoyez une photographie du pneu avec la commande /analyze en légende."
            return self._show(*self._call("POST", "/analyze", tg_id, data={"question": args}, files={"file": ("photo.png", photo, "image/png")}), tg_id)
        if command in ("history", "tickets"):
            eq = args.strip().upper()
            code, data = self._call("GET", f"/{command}/{eq}", tg_id)
            if code >= 400:
                return self._show(code, data, tg_id)
            if command == "history":
                rows = data.get("interventions", [])
                return f"Historique de {eq} :\n" + ("\n".join(f"- {r['date']} {r['kind']} : {r['note']}" for r in rows[:8]) or "aucune intervention")
            rows = data.get("tickets", [])
            return f"Tickets ouverts sur {eq} :\n" + ("\n".join(f"- {r['ticket_id']} : {r['title']}" for r in rows) or "aucun")
        if command == "create_ticket":
            return self._show(*self._call("POST", "/ask", tg_id, json={"question": f"Prépare un ticket de remplacement. {args}"}), tg_id)
        if command == "approve":
            pa = self.pending.get(tg_id)
            if not pa:
                return "Aucun brouillon en attente : utilisez d'abord /create_ticket."
            code, data = self._call("POST", "/tickets/approve", tg_id, json={"pending_id": pa["pending_id"], "content_hash": pa["content_hash"]})
            self.pending.pop(tg_id, None)
            return self._show(code, data, tg_id)
        if command == "cancel":
            pa = self.pending.pop(tg_id, None)
            if not pa:
                return "Rien à annuler."
            self._call("POST", "/tickets/cancel", tg_id, json={"pending_id": pa["pending_id"]})
            return "Brouillon annulé."
        return "Commande inconnue.\n" + HELP
