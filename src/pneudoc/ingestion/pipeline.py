"""Pipeline d'ingestion : PDF -> éléments -> métadonnées + fichiers + index vectoriel."""
from __future__ import annotations

import json
from pathlib import Path

from ..audit import audit
from ..config import Settings
from ..retrieval.embedder import make_embedder, make_image_encoder
from ..retrieval.retriever import Retriever
from ..retrieval.store import FIGURE_COLLECTION, TEXT_COLLECTION, VectorIndex
from ..storage.files import make_file_store
from ..storage.metadata import MetadataStore
from .corpus_gen import generate_corpus
from .extract import extract_pdf


def _load_manifest(corpus_dir: Path) -> dict[str, dict]:
    mf = corpus_dir / "manifest.json"
    if not mf.exists():
        return {}
    return {d["file"]: d for d in json.loads(mf.read_text(encoding="utf-8"))["documents"]}


def ensure_corpus(settings: Settings) -> None:
    if not list(settings.corpus_dir.glob("*.pdf")):
        generate_corpus(settings.corpus_dir)


def build_index(settings: Settings, meta: MetadataStore | None = None, index: VectorIndex | None = None,
                embedder=None, image_encoder=None, files=None) -> dict:
    """Ingère tout le corpus (idempotent : reconstruit l'index) et retourne les composants."""
    settings.ensure_dirs()
    ensure_corpus(settings)
    meta = meta or MetadataStore(settings.database_url)
    index = index or VectorIndex(settings.qdrant_url)
    embedder = embedder or make_embedder(settings)
    image_encoder = image_encoder or make_image_encoder(settings, embedder)
    files = files or make_file_store(settings)
    manifest = _load_manifest(settings.corpus_dir)

    meta.clear()
    text_els, fig_els, fig_imgs = [], [], []
    for pdf in sorted(settings.corpus_dir.glob("*.pdf")):
        info = manifest.get(pdf.name, {"document_id": pdf.stem, "title": pdf.stem, "version": "0",
                                       "family": "AB", "allowed_groups": ["technicien"]})
        file_key = f"documents/{pdf.name}"
        files.put(file_key, pdf.read_bytes(), "application/pdf")
        meta.upsert_document({**info, "file_key": file_key})
        extracted = extract_pdf(pdf, info)
        elements = []
        for ex in extracted:
            e = ex.element
            if e.kind == "figure" and ex.image_bytes:
                e.image_key = f"figures/{e.element_id.replace(':', '_')}.png"
                files.put(e.image_key, ex.image_bytes, "image/png")
                fig_els.append(e)
                fig_imgs.append(ex.image_bytes)
            if e.kind in ("text", "table"):
                text_els.append(e)
            elements.append(e)
        meta.upsert_elements(elements)

    index.recreate(TEXT_COLLECTION, embedder.dim)
    index.recreate(FIGURE_COLLECTION, image_encoder.dim)
    if text_els:
        index.upsert(TEXT_COLLECTION, text_els, embedder.embed([f"{e.title}. {e.text}" for e in text_els]))
    if fig_els:
        index.upsert(FIGURE_COLLECTION, fig_els, image_encoder.embed_figures([e.text for e in fig_els], fig_imgs))
    audit(settings, "index_built", None, documents=meta.count_documents(), elements=meta.count_elements(),
          embedder=embedder.name, image_encoder=image_encoder.name)
    return {"meta": meta, "index": index, "embedder": embedder, "image_encoder": image_encoder, "files": files}


def make_retriever(settings: Settings, reranker=None, **kw) -> tuple[Retriever, dict]:
    parts = build_index(settings, **kw)
    r = Retriever(parts["meta"], parts["index"], parts["embedder"], parts["image_encoder"], reranker)
    return r, parts
