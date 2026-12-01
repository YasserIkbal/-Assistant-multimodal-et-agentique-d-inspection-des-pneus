"""Vérité terrain de pertinence pour l'évaluation (JAMAIS utilisée par la recherche elle-même)."""
from __future__ import annotations

import json
from pathlib import Path

from ..ingestion.extract import normalize
from ..ingestion.models import Element


def build_truth(elements: list[Element], corpus_dir: Path) -> dict[str, dict]:
    """element_id -> {"tags": [topic_id...], "family": "A|B|AB"} via le manifeste du générateur."""
    manifest = json.loads((Path(corpus_dir) / "manifest.json").read_text(encoding="utf-8"))
    by_doc = {d["document_id"]: d for d in manifest["documents"]}
    truth: dict[str, dict] = {}
    for el in elements:
        doc = by_doc.get(el.document_id)
        if not doc:
            continue
        text = normalize(el.text)
        for it in doc["items"]:
            if it["match"] and it["match"] in text:
                truth[el.element_id] = {"tags": it["tags"], "family": it["family"], "kind": it["kind"],
                                        "figure_kind": it.get("figure_kind")}
                break
    return truth


def is_relevant(truth: dict[str, dict], element_id: str, topic: str, family: str) -> bool:
    t = truth.get(element_id)
    if not t or topic not in t["tags"]:
        return False
    return t["family"] in (family, "AB") if family in ("A", "B") else True
