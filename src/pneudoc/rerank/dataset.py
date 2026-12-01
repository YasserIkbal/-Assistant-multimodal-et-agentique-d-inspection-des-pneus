"""Jeu de questions et jeu d'adaptation du reranker (800 à 1 500 exemples vérifiés, séparés par SUJET).

Chaque exemple : question, passage pertinent (vérité terrain issue du générateur) et passage négatif difficile
(autre famille de pneus, ou sujet voisin). Séparation train/val/test par sujet technique pour éviter les fuites.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from ..ingestion.topics import AB_PREFIXES, FIGURE_KINDS, NOUNS, Q_PREFIXES, TOPICS, topic_families
from ..retrieval.retriever import Retriever
from ..retrieval.truth import is_relevant


def _lower_first(s: str) -> str:
    return s[0].lower() + s[1:] if s else s


def generate_questions(seed: int = 7, target: int = 1200) -> list[dict]:
    rng = random.Random(seed)
    qs: list[dict] = []
    for tid, t in TOPICS.items():
        fams = topic_families(tid)
        for fam in fams:
            for tpl in t["q"]:
                if fam == "AB":
                    for pre in AB_PREFIXES:
                        q = tpl if not pre else pre + _lower_first(tpl)
                        qs.append({"question": q, "topic": tid, "family": "AB", "modality": "text", "kw": t["kw"]["AB"]})
                else:
                    for noun in NOUNS[fam]:
                        for pre in Q_PREFIXES:
                            q = tpl.format(n=noun)
                            q = q if not pre else pre + _lower_first(q)
                            qs.append({"question": q, "topic": tid, "family": fam, "modality": "text", "kw": t["kw"][fam]})
    for kind, spec in FIGURE_KINDS.items():
        for tpl in spec["q"]:
            for suffix, fam in (("", "AB"), (" pour un pneu tourisme", "A"), (" pour un pneu poids lourd", "B")):
                qs.append({"question": tpl + suffix, "topic": f"fig:{kind}", "family": fam, "modality": "figure", "kw": []})
    # dédoublonnage et échantillonnage reproductible
    seen, uniq = set(), []
    for q in qs:
        key = (q["question"], q["family"])
        if key not in seen:
            seen.add(key)
            uniq.append(q)
    rng.shuffle(uniq)
    figure_qs = [q for q in uniq if q["modality"] == "figure"]
    text_qs = [q for q in uniq if q["modality"] == "text"][: max(0, target - len(figure_qs))]
    out = text_qs + figure_qs
    for i, q in enumerate(out):
        q["qid"] = f"q{i:04d}"
    return out


def split_topics(seed: int = 7) -> dict[str, str]:
    """Attribue chaque sujet à train / val / test (≈ 60 / 15 / 25 %), figures comprises."""
    rng = random.Random(seed)
    topics = sorted(TOPICS)
    rng.shuffle(topics)
    n = len(topics)
    cut_train, cut_val = int(n * 0.60), int(n * 0.75)
    mapping = {t: ("train" if i < cut_train else "val" if i < cut_val else "test") for i, t in enumerate(topics)}
    mapping.update({"fig:sidewall": "train", "fig:wear": "train", "fig:damage": "test", "fig:positions": "val"})
    return mapping


def relevant_ids(truth: dict, topic: str, family: str, elements: dict) -> set[str]:
    out = set()
    for eid, t in truth.items():
        if topic.startswith("fig:"):
            if t["kind"] == "figure" and t.get("figure_kind") == topic[4:] and (family == "AB" or t["family"] in (family, "AB")):
                out.add(eid)
        elif t["kind"] != "figure" and is_relevant(truth, eid, topic, family):
            out.add(eid)
    return out


def build_dataset(retriever: Retriever, truth: dict, groups: list[str], out_dir: Path, seed: int = 7, target: int = 1200) -> dict:
    """Écrit adaptation_{train,val,test}.jsonl et questions.json ; retourne les statistiques."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    split_of = split_topics(seed)
    questions = generate_questions(seed, target)
    rows = {"train": [], "val": [], "test": []}
    skipped = 0
    for q in questions:
        rel = relevant_ids(truth, q["topic"], q["family"], retriever._elements)
        q["split"] = split_of[q["topic"]]
        q["n_relevant"] = len(rel)
        cands = retriever.candidates(q["question"], groups, k=30)
        pos = next((h for h in cands if h.element.element_id in rel), None)
        negs = [h for h in cands if h.element.element_id not in rel]
        if pos is None or not negs:
            skipped += 1
            q["has_positive_in_pool"] = False
            continue
        q["has_positive_in_pool"] = True
        # négatif difficile : même sujet dans l'autre famille si présent, sinon meilleur non pertinent
        def other_family(h):
            t = truth.get(h.element.element_id, {})
            return q["topic"] in t.get("tags", []) and t.get("family") not in (q["family"], "AB")
        neg = next((h for h in negs if other_family(h)), negs[0])
        why = "autre famille de pneus, même sujet" if other_family(neg) else "meilleur candidat non pertinent"
        rows[q["split"]].append({
            "id": q["qid"], "split": q["split"], "question": q["question"], "topic": q["topic"], "family": q["family"],
            "modality": q["modality"],
            "positive": {"element_id": pos.element.element_id, "text": pos.element.text},
            "hard_negative": {"element_id": neg.element.element_id, "text": neg.element.text, "why": why},
        })
    for split, items in rows.items():
        with open(out_dir / f"adaptation_{split}.jsonl", "w", encoding="utf-8") as fh:
            for it in items:
                fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    (out_dir / "questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=1), encoding="utf-8")
    stats = {"questions": len(questions), "skipped_no_positive_in_pool": skipped,
             **{f"triples_{k}": len(v) for k, v in rows.items()}, "triples_total": sum(len(v) for v in rows.values())}
    (out_dir / "dataset_stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    return stats
