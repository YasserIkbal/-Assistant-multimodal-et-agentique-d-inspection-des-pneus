"""Rerankers : aucun / d'origine (lexical) / adapté (modèle appris sur le jeu d'adaptation).

Le reranker « adapté » de ce dépôt est un modèle logistique léger sur des caractéristiques de
(requête, passage) : il fonctionne hors ligne. Le script train_cross_encoder.py fournit la voie
« réelle » (cross-encodeur multilingue) à exécuter sur GPU.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

from ..retrieval.bm25 import tokenize
from ..retrieval.retriever import Hit, detect_family, wants_figure

FEATURE_NAMES = [
    "rrf", "dense", "bm25", "figure_score", "in_dense", "in_bm25", "in_figure", "coverage", "title_coverage",
    "fam_match", "fam_mismatch", "is_figure", "figure_without_request", "figure_with_request", "is_table", "log_len",
]


def _cov(q: set[str], d: set[str]) -> float:
    return len(q & d) / len(q) if q else 0.0


def features(query: str, hit: Hit) -> list[float]:
    qt = set(tokenize(query))
    el = hit.element
    dt = set(tokenize(el.text))
    tt = set(tokenize(el.title))
    qf = detect_family(query)
    fam_match = 1.0 if (qf and el.tire_family == qf) else 0.0
    fam_mismatch = 1.0 if (qf and el.tire_family in ("A", "B") and el.tire_family != qf) else 0.0
    is_fig = 1.0 if el.kind == "figure" else 0.0
    wf = 1.0 if wants_figure(query) else 0.0
    s = hit.scores
    return [s.get("rrf", 0.0) * 60, s.get("dense", 0.0), s.get("bm25", 0.0), s.get("figure", 0.0), s.get("in_dense", 0.0),
            s.get("in_bm25", 0.0), s.get("in_figure", 0.0), _cov(qt, dt), _cov(qt, tt), fam_match, fam_mismatch, is_fig,
            is_fig * (1 - wf), is_fig * wf, 1.0 if el.kind == "table" else 0.0, math.log(1 + len(el.text))]


class NoReranker:
    name = "none"
    version = "none"

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        return sorted(hits, key=lambda h: -h.scores.get("rrf", 0.0))


class BaseReranker:
    """« Reranker d'origine » : recouvrement lexical requête/passage, sans connaissance de la famille ni de la modalité."""

    name = "base-lexical"
    version = "base-lexical-v1"

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        qt = set(tokenize(query))
        for h in hits:
            h.score = _cov(qt, set(tokenize(h.element.text))) + 0.2 * h.scores.get("dense", 0.0)
            h.scores["rerank"] = h.score
        return sorted(hits, key=lambda h: -h.score)


class FeatureReranker:
    """Reranker adapté : régression logistique standardisée entraînée sur le jeu d'adaptation (versionné)."""

    name = "adapted-feature"

    def __init__(self, coef: list[float], intercept: float, mean: list[float], scale: list[float], meta: dict | None = None):
        self.coef, self.intercept = np.array(coef), float(intercept)
        self.mean, self.scale = np.array(mean), np.array(scale)
        self.meta = meta or {}
        blob = json.dumps({"c": coef, "i": intercept}, sort_keys=True).encode()
        self.version = f"adapted-feature-v1-{hashlib.sha1(blob).hexdigest()[:8]}"

    def _score(self, x: np.ndarray) -> np.ndarray:
        z = (x - self.mean) / np.where(self.scale == 0, 1, self.scale)
        return z @ self.coef + self.intercept

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        if not hits:
            return hits
        x = np.array([features(query, h) for h in hits])
        sc = self._score(x)
        for h, s in zip(hits, sc):
            h.score = float(s)
            h.scores["rerank"] = float(s)
        return sorted(hits, key=lambda h: -h.score)

    def save(self, path: Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps({"coef": self.coef.tolist(), "intercept": self.intercept, "mean": self.mean.tolist(),
                                          "scale": self.scale.tolist(), "features": FEATURE_NAMES, "meta": self.meta,
                                          "version": self.version}, indent=1), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "FeatureReranker":
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(d["coef"], d["intercept"], d["mean"], d["scale"], d.get("meta"))


def load_reranker(settings, name: str | None = None):
    """Sélectionne le reranker : adapté si le fichier versionné existe, sinon d'origine."""
    path = settings.data_dir / "models" / "reranker.json"
    if name == "none":
        return NoReranker()
    if name == "base":
        return BaseReranker()
    if path.exists():
        return FeatureReranker.load(path)
    return BaseReranker()
