"""Embeddings : repli hors ligne (hachage lexical) ou BGE-M3 ; encodeur texte-image optionnel (CLIP)."""
from __future__ import annotations

from typing import Protocol

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer


class Embedder(Protocol):
    dim: int
    name: str

    def embed(self, texts: list[str]) -> np.ndarray: ...


class HashingEmbedder:
    """Embedding déterministe et sans modèle (caractères n-grammes + mots), pour tests et démo hors ligne."""

    name = "hashing-v1"

    def __init__(self, dim_char: int = 2048, dim_word: int = 2048):
        self.dim = dim_char + dim_word
        common = dict(alternate_sign=False, norm="l2", strip_accents="unicode", lowercase=True)
        self._char = HashingVectorizer(n_features=dim_char, analyzer="char_wb", ngram_range=(3, 5), **common)
        self._word = HashingVectorizer(n_features=dim_word, analyzer="word", ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b", **common)

    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        a = self._char.transform(texts).toarray()
        b = self._word.transform(texts).toarray()
        m = np.hstack([a, b]).astype(np.float32)
        n = np.linalg.norm(m, axis=1, keepdims=True)
        n[n == 0] = 1.0
        return m / n


class BGEM3Embedder:
    """BGE-M3 via sentence-transformers (téléchargement du modèle au premier usage)."""

    name = "BAAI/bge-m3"
    dim = 1024

    def __init__(self):
        from sentence_transformers import SentenceTransformer

        self._m = SentenceTransformer("BAAI/bge-m3")

    def embed(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self._m.encode(texts, normalize_embeddings=True, show_progress_bar=False), dtype=np.float32)


class CaptionImageEncoder:
    """Repli « texte-image » : les figures sont représentées par leur légende (et le texte OCR éventuel)."""

    name = "caption-fallback"

    def __init__(self, text_embedder: Embedder):
        self.dim = text_embedder.dim
        self._e = text_embedder

    def embed_queries(self, queries: list[str]) -> np.ndarray:
        return self._e.embed(queries)

    def embed_figures(self, captions: list[str], images: list[bytes | None]) -> np.ndarray:
        return self._e.embed(captions)


class CLIPImageEncoder:
    """Encodeur texte-image multilingue compatible CLIP (sentence-transformers). Nécessite le téléchargement des modèles."""

    name = "clip-multilingual"
    dim = 512

    def __init__(self):
        from sentence_transformers import SentenceTransformer

        self._text = SentenceTransformer("sentence-transformers/clip-ViT-B-32-multilingual-v1")
        self._img = SentenceTransformer("sentence-transformers/clip-ViT-B-32")

    def embed_queries(self, queries: list[str]) -> np.ndarray:
        return np.asarray(self._text.encode(queries, normalize_embeddings=True, show_progress_bar=False), dtype=np.float32)

    def embed_figures(self, captions: list[str], images: list[bytes | None]) -> np.ndarray:
        import io
        from PIL import Image

        pics = [Image.open(io.BytesIO(b)).convert("RGB") for b in images]
        return np.asarray(self._img.encode(pics, normalize_embeddings=True, show_progress_bar=False), dtype=np.float32)


def make_embedder(settings) -> Embedder:
    if settings.embed_backend == "bge-m3":
        return BGEM3Embedder()
    return HashingEmbedder()


def make_image_encoder(settings, text_embedder: Embedder):
    if settings.clip_backend == "clip":
        return CLIPImageEncoder()
    return CaptionImageEncoder(text_embedder)
