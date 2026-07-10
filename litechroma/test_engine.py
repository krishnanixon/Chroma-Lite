"""Smoke tests for the LiteChroma engine (no Rust / onnx required)."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np

from litechroma import LiteClient


def _unit(v):
    a = np.asarray(v, dtype=np.float32)
    return (a / (np.linalg.norm(a) + 1e-12)).tolist()


def test_lite_engine_crud_and_search():
    with tempfile.TemporaryDirectory() as tmp:
        client = LiteClient(path=tmp)
        col = client.create_collection("docs", dimension=3, metric="cosine", index="flat")

        col.add(
            ids=["a", "b", "c"],
            embeddings=[
                _unit([1, 0, 0]),
                _unit([0, 1, 0]),
                _unit([0.9, 0.1, 0]),
            ],
            documents=["alpha", "beta", "almost-alpha"],
            metadatas=[{"tag": "x"}, {"tag": "y"}, {"tag": "x"}],
        )
        assert col.count() == 3

        got = col.get(ids=["a"])
        assert got["ids"] == ["a"]
        assert got["documents"] == ["alpha"]

        hits = col.search(query_embeddings=[_unit([1, 0, 0])], top_k=2)
        assert hits["ids"][0][0] == "a"
        assert len(hits["ids"][0]) == 2

        filtered = col.search(
            query_embeddings=[_unit([1, 0, 0])],
            top_k=5,
            where={"tag": "x"},
        )
        assert set(filtered["ids"][0]) == {"a", "c"}

        col.delete(["b"])
        assert col.count() == 2

        client.rename_collection("docs", "docs2")
        assert "docs2" in client.list_collections()
        assert "docs" not in client.list_collections()

        stats = client.stats()
        assert stats["collections"] == 1
        assert stats["vectors"] == 2
        client.close()


def test_persist_reload():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        c1 = LiteClient(path=path)
        col = c1.create_collection("p", dimension=2, index="flat")
        col.add(ids=["1"], embeddings=[[1.0, 0.0]], documents=["one"])
        c1.close()

        c2 = LiteClient(path=path)
        col2 = c2.get_collection("p")
        assert col2.count() == 1
        hits = col2.search([[1.0, 0.0]], top_k=1)
        assert hits["ids"][0] == ["1"]
        c2.close()


def test_metadata_ops():
    from litechroma.metadata.filter import match_where

    meta = {"n": 5, "s": "hello", "flag": True}
    assert match_where(meta, {"n": {"$gt": 3}})
    assert not match_where(meta, {"n": {"$lt": 3}})
    assert match_where(meta, {"s": {"$contains": "ell"}})
    assert match_where(meta, {"s": {"$starts_with": "he"}})
    assert match_where(meta, {"flag": {"$eq": True}})
    assert match_where(meta, {"$or": [{"n": 1}, {"n": 5}]})
