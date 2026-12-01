"""Index vectoriel Qdrant (mode mémoire, local ou serveur) avec filtrage par groupes AVANT la recherche."""
from __future__ import annotations

import uuid
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, FieldCondition, Filter, MatchAny, PointStruct, VectorParams

from ..ingestion.models import Element

TEXT_COLLECTION = "pneudoc_text"
FIGURE_COLLECTION = "pneudoc_figures"
_NS = uuid.UUID("6f1c1b1e-0000-4000-8000-00000000d0c5")


def _pid(element_id: str) -> str:
    return str(uuid.uuid5(_NS, element_id))


class VectorIndex:
    def __init__(self, url: str = ":memory:"):
        if url == ":memory:":
            self.client = QdrantClient(location=":memory:")
        elif url.startswith("http"):
            self.client = QdrantClient(url=url)
        else:
            Path(url).mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=url)

    def recreate(self, name: str, dim: int) -> None:
        if self.client.collection_exists(name):
            self.client.delete_collection(name)
        self.client.create_collection(name, vectors_config=VectorParams(size=dim, distance=Distance.COSINE))

    def count(self, name: str) -> int:
        if not self.client.collection_exists(name):
            return 0
        return self.client.count(name, exact=True).count

    def upsert(self, name: str, elements: list[Element], vectors: np.ndarray) -> None:
        points = [
            PointStruct(id=_pid(e.element_id), vector=v.tolist(),
                        payload={"element_id": e.element_id, "document_id": e.document_id, "kind": e.kind,
                                 "tire_family": e.tire_family, "allowed_groups": e.allowed_groups})
            for e, v in zip(elements, vectors)
        ]
        for i in range(0, len(points), 256):
            self.client.upsert(name, points=points[i:i + 256])

    def search(self, name: str, vector: np.ndarray, groups: list[str], limit: int = 60) -> list[tuple[str, float]]:
        """Le filtre d'autorisation est appliqué dans la requête : aucun passage interdit n'est même récupéré."""
        if not groups or not self.client.collection_exists(name):
            return []
        flt = Filter(must=[FieldCondition(key="allowed_groups", match=MatchAny(any=list(groups)))])
        res = self.client.query_points(name, query=vector.tolist(), query_filter=flt, limit=limit, with_payload=True)
        return [(p.payload["element_id"], float(p.score)) for p in res.points]
