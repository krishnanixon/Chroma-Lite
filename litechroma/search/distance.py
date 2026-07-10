"""Distance metrics for search."""

from __future__ import annotations

import numpy as np


def pairwise_distances(queries: np.ndarray, matrix: np.ndarray, metric: str) -> np.ndarray:
    """Return distance matrix (queries x matrix). Lower is better for all metrics."""
    metric = metric.lower()
    q = np.asarray(queries, dtype=np.float32)
    m = np.asarray(matrix, dtype=np.float32)
    if q.ndim == 1:
        q = q.reshape(1, -1)

    if metric in ("cosine", "cos"):
        qn = q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-12)
        mn = m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-12)
        # distance = 1 - cosine similarity
        return 1.0 - (qn @ mn.T)

    if metric in ("ip", "dot", "inner_product"):
        # negate so lower is better
        return -(q @ m.T)

    if metric in ("l2", "euclidean", "euclid"):
        # ||a-b||^2
        qq = np.sum(q * q, axis=1, keepdims=True)
        mm = np.sum(m * m, axis=1, keepdims=True).T
        return np.maximum(qq + mm - 2.0 * (q @ m.T), 0.0)

    raise ValueError(f"unsupported metric: {metric}")
