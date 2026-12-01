"""Limites de débit et plafond quotidien d'appels modèle par utilisateur (en mémoire)."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, max_requests: int, window_s: int, daily_model_calls: int):
        self.max_requests = max_requests
        self.window_s = window_s
        self.daily_model_calls = daily_model_calls
        self._hits: dict[str, deque] = defaultdict(deque)
        self._model_calls: dict[tuple[str, int], int] = defaultdict(int)
        self._lock = threading.Lock()

    def check(self, user_id: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        with self._lock:
            q = self._hits[user_id]
            while q and now - q[0] > self.window_s:
                q.popleft()
            if len(q) >= self.max_requests:
                return False
            q.append(now)
            return True

    def charge_model_calls(self, user_id: str, n: int, now: float | None = None) -> bool:
        day = int((time.time() if now is None else now) // 86400)
        with self._lock:
            used = self._model_calls[(user_id, day)]
            if used + n > self.daily_model_calls:
                return False
            self._model_calls[(user_id, day)] = used + n
            return True
