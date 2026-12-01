"""Recherche hybride : dense texte + BM25 + figures (texte-image), fusion RRF, puis reranking."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from ..ingestion.models import Element
from ..storage.metadata import MetadataStore
from .bm25 import BM25Index, tokenize
from .store import FIGURE_COLLECTION, TEXT_COLLECTION, VectorIndex

RRF_K = 60

_A_RE = re.compile(r"tourisme|voiture|utilitaire l[ée]ger|\bvl\b|berline", re.I)
_B_RE = re.compile(r"poids[- ]lourds?|camion|agricole|tracteur|jumel|essieu|\bpl\b", re.I)
# Mots « de question » sans contenu technique : ignorés par la porte de pertinence
_FILLER = {"signif", "veut", "dire", "lire", "fait", "faut", "doit", "peut", "pourqu", "quand", "avoir", "regle", "quell", "quel",
           "concre", "import", "exist", "sert", "servir", "utili", "inter", "compre", "conna", "savoir", "repere", "trouve",
           "fonct", "consis", "signi", "correc", "bien", "tout", "autre", "quelqu", "quelle", "comme", "faire", "doive", "donne"}


def stems(text: str) -> list[str]:
    return [t[:6] for t in tokenize(text) if t[:6] not in _FILLER]


_FIG_RE = re.compile(r"sch[ée]ma|figure|montre|illustr|ressemble|visuel|image", re.I)


def detect_family(query: str) -> str | None:
    a, b = bool(_A_RE.search(query)), bool(_B_RE.search(query))
    if a and not b:
        return "A"
    if b and not a:
        return "B"
    return None


def wants_figure(query: str) -> bool:
    return bool(_FIG_RE.search(query))


@dataclass
class Hit:
    element: Element
    scores: dict[str, float] = field(default_factory=dict)
    score: float = 0.0


def rrf(rankings: dict[str, list[str]], k: int = RRF_K, weights: dict[str, float] | None = None) -> dict[str, float]:
    """Reciprocal Rank Fusion pondérée : score = somme_c  w_c / (k + rang_c)."""
    fused: dict[str, float] = {}
    for name, ranking in rankings.items():
        w = (weights or {}).get(name, 1.0)
        for r, eid in enumerate(ranking, start=1):
            fused[eid] = fused.get(eid, 0.0) + w / (k + r)
    return fused


def allowed(element: Element, groups: list[str]) -> bool:
    return bool(set(element.allowed_groups) & set(groups))


class Retriever:
    def __init__(self, meta: MetadataStore, index: VectorIndex, embedder, image_encoder, reranker=None):
        self.meta, self.index, self.embedder, self.image_encoder = meta, index, embedder, image_encoder
        self.reranker = reranker
        self._elements: dict[str, Element] = {}
        self._bm25: BM25Index | None = None
        self.refresh()

    def _df(self, groups: list[str]):
        key = tuple(sorted(groups))
        cache = self.__dict__.setdefault("_df_cache", {})
        if key not in cache:
            df: Counter = Counter()
            n = 0
            for e in self._elements.values():
                if allowed(e, groups):
                    n += 1
                    df.update(set(stems(f"{e.title} {e.text}")))
            cache[key] = (df, n)
        return cache[key]

    def relevance(self, query: str, text: str, groups: list[str]) -> float:
        """Couverture des termes de la requête dans le passage, pondérée par leur rareté DANS LE CORPUS AUTORISÉ.

        Un terme absent de tout le corpus accessible compte au maximum : la question n'est alors pas couverte.
        """
        toks = set(stems(query))
        if not toks:
            return 0.0
        df, n = self._df(groups)
        w = {t: math.log(1 + (n + 1) / (df.get(t, 0) + 0.5)) for t in toks}
        doc = set(stems(text))
        return sum(w[t] for t in toks if t in doc) / sum(w.values())

    def refresh(self) -> None:
        self.__dict__["_df_cache"] = {}
        els = self.meta.list_elements()
        self._elements = {e.element_id: e for e in els}
        self._bm25 = BM25Index([e.element_id for e in els], [f"{e.title} {e.text}" for e in els])

    def candidates(self, query: str, groups: list[str], k: int = 30) -> list[Hit]:
        """Étapes : filtrage des droits → recherche dense/BM25/figures → fusion RRF (sans reranking)."""
        if not groups:
            return []
        allowed_ids = {eid for eid, e in self._elements.items() if allowed(e, groups)}
        qv = self.embedder.embed([query])[0]
        dense = self.index.search(TEXT_COLLECTION, qv, groups, limit=60)
        qfig = self.image_encoder.embed_queries([query])[0]
        fig = self.index.search(FIGURE_COLLECTION, qfig, groups, limit=20)
        bm = self._bm25.score(query, allowed_ids, limit=60) if self._bm25 else []
        rankings = {"dense": [e for e, _ in dense], "bm25": [e for e, _ in bm], "figure": [e for e, _ in fig]}
        # Les figures pèsent moins quand la question ne demande pas explicitement un schéma
        fused = rrf(rankings, weights={"figure": 1.0 if wants_figure(query) else 0.4})
        d_map, b_map, f_map = dict(dense), dict(bm), dict(fig)
        d_floor = min(d_map.values()) if d_map else 0.0
        f_floor = min(f_map.values()) if f_map else 0.0
        b_max = max(b_map.values()) if b_map else 1.0
        hits: list[Hit] = []
        for eid, s in sorted(fused.items(), key=lambda x: -x[1])[:k]:
            el = self._elements.get(eid)
            if el is None or eid not in allowed_ids:  # défense en profondeur
                continue
            hits.append(Hit(el, {"rrf": s, "dense": d_map.get(eid, d_floor), "bm25": b_map.get(eid, 0.0) / (b_max or 1.0),
                                 "figure": f_map.get(eid, f_floor), "in_dense": float(eid in d_map), "in_bm25": float(eid in b_map),
                                 "in_figure": float(eid in f_map)}, s))
        return hits

    def search(self, query: str, groups: list[str], k: int = 5, rerank: bool = True, pool: int = 30) -> list[Hit]:
        hits = self.candidates(query, groups, k=pool)
        if rerank and self.reranker is not None:
            hits = self.reranker.rerank(query, hits)
        return hits[:k]
