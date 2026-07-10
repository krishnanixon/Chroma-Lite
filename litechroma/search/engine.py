"""Search helpers."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from litechroma.index.base import VectorIndex
from litechroma.metadata.filter import match_where


def search_collection(
    index: VectorIndex,
    query_embeddings: Sequence[Sequence[float]],
    *,
    top_k: int = 10,
    where: Optional[Dict[str, Any]] = None,
    score_threshold: Optional[float] = None,
    rows_by_offset: Dict[int, Dict[str, Any]],
    include_metadata: bool = True,
    include_documents: bool = True,
    include_embeddings: bool = False,
    include_distances: bool = True,
) -> Dict[str, Any]:
    """Run top-k search for one or more query vectors."""
    all_ids: List[List[str]] = []
    all_distances: List[List[float]] = []
    all_metadatas: List[List[Optional[Dict[str, Any]]]] = []
    all_documents: List[List[Optional[str]]] = []
    all_embeddings: List[List[Optional[List[float]]]] = []

    allowed: Optional[List[int]] = None
    if where:
        allowed = [
            offset
            for offset, row in rows_by_offset.items()
            if not row.get("deleted") and match_where(row.get("metadata"), where)
        ]

    for q in query_embeddings:
        hits = index.search(np.asarray(q, dtype=np.float32), top_k=top_k, allowed=allowed)
        ids: List[str] = []
        distances: List[float] = []
        metadatas: List[Optional[Dict[str, Any]]] = []
        documents: List[Optional[str]] = []
        embeddings: List[Optional[List[float]]] = []
        for offset, dist in hits:
            if score_threshold is not None and dist > score_threshold:
                continue
            row = rows_by_offset.get(offset)
            if row is None or row.get("deleted"):
                continue
            ids.append(row["id"])
            distances.append(dist)
            if include_metadata:
                metadatas.append(row.get("metadata"))
            if include_documents:
                documents.append(row.get("document"))
            if include_embeddings:
                embeddings.append(row.get("embedding"))
        all_ids.append(ids)
        all_distances.append(distances)
        all_metadatas.append(metadatas)
        all_documents.append(documents)
        all_embeddings.append(embeddings)

    result: Dict[str, Any] = {"ids": all_ids}
    if include_distances:
        result["distances"] = all_distances
    if include_metadata:
        result["metadatas"] = all_metadatas
    if include_documents:
        result["documents"] = all_documents
    if include_embeddings:
        result["embeddings"] = all_embeddings
    return result
