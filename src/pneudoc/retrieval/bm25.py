"""BM25 léger (français) sur les éléments autorisés."""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

STOP = set("le la les l un une des de du d et ou en a au aux ce cet cette ces il elle on que qui quoi quel quelle quels quelles "
           "est sont etre pour par sur sous dans avec sans se sa son ses leur leurs ne pas plus tres comment quand faut-il faut "
           "peut-on peut a-t-il y s n qu".split())


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def tokenize(text: str) -> list[str]:
    text = strip_accents(text.lower())
    toks = re.findall(r"[a-z0-9]+(?:[,.][0-9]+)?", text)
    out = []
    for t in toks:
        if t in STOP or len(t) < 2:
            continue
        if len(t) > 4 and t.endswith(("s", "x")):
            t = t[:-1]
        out.append(t)
    return out


class BM25Index:
    def __init__(self, ids: list[str], texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.ids = ids
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(t)) for t in texts]
        self.len = [sum(c.values()) for c in self.docs]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 0.0
        df: Counter = Counter()
        for c in self.docs:
            df.update(c.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.pos = {i: k for k, i in enumerate(ids)}

    def score(self, query: str, allowed: set[str] | None = None, limit: int = 60) -> list[tuple[str, float]]:
        q = tokenize(query)
        if not q:
            return []
        scored = []
        for k, (eid, c) in enumerate(zip(self.ids, self.docs)):
            if allowed is not None and eid not in allowed:
                continue
            s = 0.0
            for t in q:
                f = c.get(t, 0)
                if f:
                    s += self.idf.get(t, 0) * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[k] / (self.avg or 1)))
            if s > 0:
                scored.append((eid, s))
        scored.sort(key=lambda x: -x[1])
        return scored[:limit]
