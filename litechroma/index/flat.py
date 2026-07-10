"""Brute-force (flat) vector index — default for small collections / edge."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from litechroma.search.distance import pairwise_distances


class FlatIndex:
    def __init__(self, dimension: int, metric: str = "cosine") -> None:
        self.dimension = dimension
        self.metric = metric
        self._ids: List[int] = []
        self._id_to_pos: Dict[int, int] = {}
        self._vectors: Optional[np.ndarray] = None

    def add(self, ids: Sequence[int], vectors: np.ndarray) -> None:
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)
        if vectors.shape[1] != self.dimension:
            raise ValueError(
                f"expected dimension {self.dimension}, got {vectors.shape[1]}"
            )
        for i, rid in enumerate(ids):
            if rid in self._id_to_pos:
                pos = self._id_to_pos[rid]
                assert self._vectors is not None
                self._vectors[pos] = vectors[i]
            else:
                self._id_to_pos[rid] = len(self._ids)
                self._ids.append(rid)
                if self._vectors is None:
                    self._vectors = vectors[i : i + 1].copy()
                else:
                    self._vectors = np.vstack([self._vectors, vectors[i : i + 1]])

    def remove(self, ids: Sequence[int]) -> None:
        for rid in ids:
            pos = self._id_to_pos.pop(rid, None)
            if pos is None or self._vectors is None:
                continue
            self._ids.pop(pos)
            self._vectors = np.delete(self._vectors, pos, axis=0)
            # rebuild map
            self._id_to_pos = {i: p for p, i in enumerate(self._ids)}

    def search(
        self,
        query: np.ndarray,
        top_k: int,
        allowed: Optional[Sequence[int]] = None,
    ) -> List[Tuple[int, float]]:
        if self._vectors is None or len(self._ids) == 0:
            return []
        query = np.asarray(query, dtype=np.float32).reshape(1, -1)
        if allowed is not None:
            allowed_set = set(allowed)
            mask = [i for i, rid in enumerate(self._ids) if rid in allowed_set]
            if not mask:
                return []
            matrix = self._vectors[mask]
            ids = [self._ids[i] for i in mask]
        else:
            matrix = self._vectors
            ids = self._ids

        dists = pairwise_distances(query, matrix, self.metric)[0]
        k = min(top_k, len(ids))
        if k <= 0:
            return []
        idx = np.argpartition(dists, k - 1)[:k]
        idx = idx[np.argsort(dists[idx])]
        return [(ids[int(i)], float(dists[int(i)])) for i in idx]

    def save(self, path: str) -> None:
        # Flat index is rebuilt from vectors.bin; persist a tiny marker.
        with open(path, "wb") as f:
            f.write(b"FLAT\x00")

    def load(self, path: str) -> None:
        return
