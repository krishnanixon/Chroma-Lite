"""Pluggable vector index interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Sequence, Tuple

import numpy as np


class VectorIndex(ABC):
    @abstractmethod
    def add(self, ids: Sequence[int], vectors: np.ndarray) -> None:
        ...

    @abstractmethod
    def remove(self, ids: Sequence[int]) -> None:
        ...

    @abstractmethod
    def search(
        self,
        query: np.ndarray,
        top_k: int,
        allowed: Optional[Sequence[int]] = None,
    ) -> List[Tuple[int, float]]:
        """Return (row_id, distance) sorted best-first."""
        ...

    @abstractmethod
    def save(self, path: str) -> None:
        ...

    @abstractmethod
    def load(self, path: str) -> None:
        ...


def create_index(kind: str, dimension: int, metric: str = "cosine") -> VectorIndex:
    kind = (kind or "flat").lower()
    if kind == "hnsw":
        try:
            from litechroma.index.hnsw import HnswIndex

            return HnswIndex(dimension=dimension, metric=metric)
        except Exception:
            # Fall back when hnswlib is unavailable
            from litechroma.index.flat import FlatIndex

            return FlatIndex(dimension=dimension, metric=metric)
    from litechroma.index.flat import FlatIndex

    return FlatIndex(dimension=dimension, metric=metric)
