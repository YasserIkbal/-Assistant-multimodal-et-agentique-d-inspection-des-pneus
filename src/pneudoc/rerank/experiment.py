"""Expérience comparative : sans reranker / reranker d'origine / reranker adapté (nDCG@5, MRR@10).

Entraînement sur les sujets 'train', choix de l'hyperparamètre C sur 'val', mesure finale sur 'test'.
Les résultats sont rapportés tels qu'observés (y compris sans amélioration).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from ..config import Settings
from ..ingestion.pipeline import make_retriever
from ..retrieval.truth import build_truth
from .dataset import build_dataset, relevant_ids
from .metrics import bootstrap_ci, mrr_at_k, ndcg_at_k
from .rerankers import FEATURE_NAMES, BaseReranker, FeatureReranker, NoReranker, features

ALL_GROUPS = ["public", "technicien", "responsable"]


def _candidates_with_labels(retriever, truth, questions, split):
    data = []
    for q in questions:
        if q["split"] != split:
            continue
        rel = relevant_ids(truth, q["topic"], q["family"], retriever._elements)
        if not rel:
            continue
        hits = retriever.candidates(q["question"], ALL_GROUPS, k=30)
        data.append((q, hits, rel))
    return data


def _evaluate(reranker, data) -> dict:
    nd, mr = [], []
    for q, hits, rel in data:
        ranked = reranker.rerank(q["question"], [h for h in hits])
        rels = [1 if h.element.element_id in rel else 0 for h in ranked]
        nd.append(ndcg_at_k(rels, len(rel), 5))
        mr.append(mrr_at_k(rels, 10))
    return {"ndcg@5": float(np.mean(nd)), "mrr@10": float(np.mean(mr)), "n": len(nd), "_nd": nd, "_mr": mr}


def _fit(data, C: float):
    X, y = [], []
    for q, hits, rel in data:
        for h in hits:
            X.append(features(q["question"], h))
            y.append(1 if h.element.element_id in rel else 0)
    X, y = np.array(X), np.array(y)
    mean, scale = X.mean(0), X.std(0)
    scale[scale == 0] = 1.0
    clf = LogisticRegression(C=C, max_iter=2000, class_weight="balanced")
    clf.fit((X - mean) / scale, y)
    return clf, mean, scale, len(y)


def run_experiment(settings: Settings, out_dir: Path | None = None, seed: int = 7, target: int = 1200, save_model: bool = True) -> dict:
    t0 = time.time()
    out_dir = Path(out_dir or settings.data_dir / "rerank")
    retriever, parts = make_retriever(settings)
    truth = build_truth(parts["meta"].list_elements(), settings.corpus_dir)
    stats = build_dataset(retriever, truth, ALL_GROUPS, out_dir, seed=seed, target=target)
    questions = json.loads((out_dir / "questions.json").read_text(encoding="utf-8"))
    train = _candidates_with_labels(retriever, truth, questions, "train")
    val = _candidates_with_labels(retriever, truth, questions, "val")
    test = _candidates_with_labels(retriever, truth, questions, "test")

    best = None
    for C in (0.01, 0.1, 1.0, 10.0):
        clf, mean, scale, n_pairs = _fit(train, C)
        rr = FeatureReranker(clf.coef_[0].tolist(), float(clf.intercept_[0]), mean.tolist(), scale.tolist())
        v = _evaluate(rr, val)
        if best is None or v["ndcg@5"] > best[0]:
            best = (v["ndcg@5"], C, rr, n_pairs)
    _, C, adapted, n_pairs = best
    adapted.meta = {"trained_on": "questions train (sujets disjoints du test)", "C": C, "n_pairs": n_pairs,
                    "dataset": stats, "features": FEATURE_NAMES, "seed": seed}
    if save_model:
        adapted.save(settings.data_dir / "models" / "reranker.json")

    results = {}
    for name, rr in (("sans_reranker", NoReranker()), ("reranker_origine", BaseReranker()), ("reranker_adapte", adapted)):
        results[name] = _evaluate(rr, test)
    base_nd = results["sans_reranker"]["_nd"]
    for name in ("reranker_origine", "reranker_adapte"):
        diff = [a - b for a, b in zip(results[name]["_nd"], base_nd)]
        results[name]["delta_ndcg@5_vs_sans"] = float(np.mean(diff))
        results[name]["delta_ci95"] = list(bootstrap_ci(diff))
    for r in results.values():
        r["ndcg@5_ci95"] = list(bootstrap_ci(r["_nd"]))
        r["mrr@10_ci95"] = list(bootstrap_ci(r["_mr"]))
        r.pop("_nd"), r.pop("_mr")
    report = {"seed": seed, "dataset": stats, "reranker_version": adapted.version, "C": C,
              "split": {"train_q": len(train), "val_q": len(val), "test_q": len(test)},
              "results": results, "duration_s": round(time.time() - t0, 1),
              "note": "Embeddings de repli 'hashing' et corpus synthétique : résultats indicatifs, non généralisables."}
    (out_dir / "reranker_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_experiment(Settings.from_env())
    print(json.dumps(rep, ensure_ascii=False, indent=1))
