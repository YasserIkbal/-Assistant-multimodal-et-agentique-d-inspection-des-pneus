"""Métriques de classement : nDCG@k et MRR@k (pertinence binaire)."""
from __future__ import annotations

import math
import random


def ndcg_at_k(rels: list[int], total_relevant: int, k: int = 5) -> float:
    dcg = sum(r / math.log2(i + 2) for i, r in enumerate(rels[:k]))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(total_relevant, k)))
    return dcg / ideal if ideal > 0 else 0.0


def mrr_at_k(rels: list[int], k: int = 10) -> float:
    for i, r in enumerate(rels[:k]):
        if r:
            return 1.0 / (i + 1)
    return 0.0


def bootstrap_ci(values: list[float], n: int = 1000, seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    rng = random.Random(seed)
    if not values:
        return (0.0, 0.0)
    means = []
    for _ in range(n):
        sample = [values[rng.randrange(len(values))] for _ in values]
        means.append(sum(sample) / len(sample))
    means.sort()
    return means[int(alpha / 2 * n)], means[int((1 - alpha / 2) * n) - 1]
