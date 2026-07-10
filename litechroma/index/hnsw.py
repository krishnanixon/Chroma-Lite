"""Optional HNSW index via hnswlib (falls back if missing)."""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

import numpy as np


class HnswIndex:
    def __init__(
        self,
        dimension: int,
        metric: str = "cosine",
        space: Optional[str] = None,
        ef_construction: int = 200,
        M: int = 16,
    ) -> None:
        import hnswlib

        self.dimension = dimension
        self.metric = metric
        space = space or _metric_to_space(metric)
        self._index = hnswlib.Index(space=space, dim=dimension)
        self._index.init_index(
            max_elements=1024, ef_construction=ef_construction, M=M
        )
        self._index.set_ef(50)
        self._count = 0
        self._active: set = set()

    def add(self, ids: Sequence[int], vectors: np.ndarray) -> None:
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)
        ids_arr = np.asarray(list(ids), dtype=np.int64)
        need = self._count + len(ids_arr)
        if need > self._index.get_max_elements():
            self._index.resize_index(max(need * 2, 1024))
        # replace existing
        for rid in ids_arr:
            if int(rid) in self._active:
                self._index.mark_deleted(int(rid))
                self._active.discard(int(rid))
        self._index.add_items(vectors, ids_arr)
        self._active.update(int(x) for x in ids_arr)
        self._count = max(self._count, int(ids_arr.max()) + 1 if len(ids_arr) else self._count)

    def remove(self, ids: Sequence[int]) -> None:
        for rid in ids:
            if int(rid) in self._active:
                self._index.mark_deleted(int(rid))
                self._active.discard(int(rid))

    def search(
        self,
        query: np.ndarray,
        top_k: int,
        allowed: Optional[Sequence[int]] = None,
    ) -> List[Tuple[int, float]]:
        if not self._active:
            return []
        query = np.asarray(query, dtype=np.float32).reshape(1, -1)
        k = min(top_k, len(self._active))
        labels, dists = self._index.knn_query(query, k=k)
        results: List[Tuple[int, float]] = []
        allowed_set = set(allowed) if allowed is not None else None
        for label, dist in zip(labels[0], dists[0]):
            rid = int(label)
            if allowed_set is not None and rid not in allowed_set:
                continue
            if rid in self._active:
                results.append((rid, float(dist)))
        if allowed_set is not None and len(results) < top_k:
            # HNSW can't filter natively; over-fetch then filter
            k2 = min(len(self._active), max(top_k * 10, top_k))
            labels, dists = self._index.knn_query(query, k=k2)
            results = []
            for label, dist in zip(labels[0], dists[0]):
                rid = int(label)
                if rid in allowed_set and rid in self._active:
                    results.append((rid, float(dist)))
                if len(results) >= top_k:
                    break
        return results[:top_k]

    def save(self, path: str) -> None:
        self._index.save_index(path)

    def load(self, path: str) -> None:
        self._index.load_index(path)
        # rebuild active set from max elements is imperfect; caller rebuilds


def _metric_to_space(metric: str) -> str:
    m = metric.lower()
    if m in ("cosine", "cos"):
        return "cosine"
    if m in ("ip", "dot", "inner_product"):
        return "ip"
    if m in ("l2", "euclidean", "euclid"):
        return "l2"
    raise ValueError(f"unsupported metric: {metric}")
