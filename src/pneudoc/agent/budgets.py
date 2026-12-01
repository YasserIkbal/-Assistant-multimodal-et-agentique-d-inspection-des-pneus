"""Budgets du prototype appliqués PAR LE CODE : appels MCP, appels modèle, durée."""
from __future__ import annotations

import time


class BudgetExceeded(Exception):
    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


def charge(state: dict, kind: str, settings, n: int = 1) -> dict:
    """Retourne la mise à jour d'état des compteurs ou lève BudgetExceeded."""
    check_time(state, settings)
    if kind == "mcp":
        used = state.get("mcp_calls", 0) + n
        if used > settings.max_mcp_calls:
            raise BudgetExceeded("appels MCP")
        return {"mcp_calls": used}
    if kind == "model":
        used = state.get("model_calls", 0) + n
        if used > settings.max_model_calls:
            raise BudgetExceeded("appels modèle")
        return {"model_calls": used}
    raise ValueError(kind)


def check_time(state: dict, settings) -> None:
    started = state.get("started")
    if started and time.time() - started > settings.max_seconds:
        raise BudgetExceeded("délai de traitement")
