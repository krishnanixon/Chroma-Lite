"""Metadata filter evaluation (JSON metadata)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def match_where(metadata: Optional[Dict[str, Any]], where: Optional[Dict[str, Any]]) -> bool:
    """Evaluate a Chroma-style where filter against one metadata dict."""
    if not where:
        return True
    if metadata is None:
        metadata = {}

    if "$and" in where:
        return all(match_where(metadata, clause) for clause in where["$and"])
    if "$or" in where:
        return any(match_where(metadata, clause) for clause in where["$or"])

    for key, expected in where.items():
        actual = metadata.get(key)
        if isinstance(expected, dict):
            if not _match_ops(actual, expected):
                return False
        else:
            if actual != expected:
                return False
    return True


def _match_ops(actual: Any, ops: Dict[str, Any]) -> bool:
    for op, value in ops.items():
        if op == "$eq":
            if actual != value:
                return False
        elif op == "$ne":
            if actual == value:
                return False
        elif op == "$gt":
            if actual is None or not (actual > value):
                return False
        elif op == "$gte":
            if actual is None or not (actual >= value):
                return False
        elif op == "$lt":
            if actual is None or not (actual < value):
                return False
        elif op == "$lte":
            if actual is None or not (actual <= value):
                return False
        elif op == "$in":
            if actual not in value:
                return False
        elif op == "$nin":
            if actual in value:
                return False
        elif op == "$contains":
            if not isinstance(actual, str) or value not in actual:
                return False
        elif op == "$starts_with" or op == "$startswith":
            if not isinstance(actual, str) or not actual.startswith(str(value)):
                return False
        elif op == "$ends_with" or op == "$endswith":
            if not isinstance(actual, str) or not actual.endswith(str(value)):
                return False
        else:
            raise ValueError(f"unsupported filter operator: {op}")
    return True


def filter_ids(
    rows: List[Dict[str, Any]],
    where: Optional[Dict[str, Any]],
) -> List[str]:
    """Return ids whose metadata matches ``where``."""
    return [r["id"] for r in rows if match_where(r.get("metadata"), where)]
