"""Collection storage: mmap float32 vectors + SQLite metadata + WAL."""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from litechroma.index.base import create_index
from litechroma.metadata.filter import match_where
from litechroma.search.engine import search_collection
from litechroma.storage.layout import CollectionPaths
from litechroma.wal.log import Wal


class CollectionStore:
    """One collection on disk."""

    def __init__(
        self,
        root: Path,
        name: str,
        *,
        dimension: Optional[int] = None,
        metric: str = "cosine",
        index_kind: str = "hnsw",
        create: bool = False,
    ) -> None:
        self.paths = CollectionPaths(root, name)
        self.name = self.paths.name
        self.metric = metric
        self.index_kind = index_kind
        self._mmap: Optional[np.memmap] = None
        self._capacity = 0
        self._conn: Optional[sqlite3.Connection] = None
        self._index = None
        self._uuid = str(uuid.uuid4())
        self.dimension = dimension or 0
        self.created_at = time.time()
        self.updated_at = self.created_at

        if self.paths.config.exists():
            self._load_config()
            self._open()
        elif create:
            if dimension is None or dimension <= 0:
                raise ValueError("dimension is required when creating a collection")
            self.dimension = dimension
            self.paths.ensure()
            self._write_config()
            self._open(create_schema=True)
        else:
            raise FileNotFoundError(f"collection not found: {name}")

    # --- lifecycle ---------------------------------------------------------

    def _write_config(self) -> None:
        cfg = {
            "uuid": self._uuid,
            "name": self.name,
            "dimension": self.dimension,
            "metric": self.metric,
            "index": self.index_kind,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
        self.paths.config.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    def _load_config(self) -> None:
        cfg = json.loads(self.paths.config.read_text(encoding="utf-8"))
        self._uuid = cfg["uuid"]
        self.name = cfg["name"]
        self.dimension = int(cfg["dimension"])
        self.metric = cfg.get("metric", "cosine")
        self.index_kind = cfg.get("index", "hnsw")
        self.created_at = float(cfg.get("created_at", time.time()))
        self.updated_at = float(cfg.get("updated_at", self.created_at))

    def _open(self, create_schema: bool = False) -> None:
        self._conn = sqlite3.connect(str(self.paths.metadata), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        if create_schema:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS vectors (
                    id TEXT PRIMARY KEY,
                    offset INTEGER NOT NULL UNIQUE,
                    metadata TEXT,
                    document TEXT,
                    deleted INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_vectors_offset ON vectors(offset);
                CREATE INDEX IF NOT EXISTS idx_vectors_deleted ON vectors(deleted);
                """
            )
            self._conn.commit()
            # empty vectors file
            self.paths.vectors.write_bytes(b"")
            self.paths.wal.touch()

        self._wal = Wal(self.paths.wal)
        self._rebuild_index()

    def close(self) -> None:
        if self._mmap is not None:
            self._mmap.flush()
            del self._mmap
            self._mmap = None
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def _ensure_capacity(self, needed: int) -> None:
        """Grow vectors.bin and remmap if needed."""
        if needed <= self._capacity and self._mmap is not None:
            return
        # close old mmap
        if self._mmap is not None:
            self._mmap.flush()
            del self._mmap
            self._mmap = None

        new_cap = max(needed, max(64, self._capacity * 2 if self._capacity else 64))
        byte_size = new_cap * self.dimension * 4
        current = self.paths.vectors.stat().st_size if self.paths.vectors.exists() else 0
        if current < byte_size:
            with open(self.paths.vectors, "ab") as f:
                f.write(b"\x00" * (byte_size - current))

        self._mmap = np.memmap(
            self.paths.vectors,
            dtype=np.float32,
            mode="r+",
            shape=(new_cap, self.dimension),
        )
        self._capacity = new_cap

    def _next_offset(self) -> int:
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT COALESCE(MAX(offset), -1) + 1 AS n FROM vectors"
        ).fetchone()
        return int(row["n"])

    def _rebuild_index(self) -> None:
        assert self._conn is not None
        self._index = create_index(self.index_kind, self.dimension, self.metric)
        rows = self._conn.execute(
            "SELECT id, offset FROM vectors WHERE deleted = 0"
        ).fetchall()
        if not rows:
            return
        max_off = max(int(r["offset"]) for r in rows) + 1
        self._ensure_capacity(max_off)
        assert self._mmap is not None
        ids = [int(r["offset"]) for r in rows]
        vectors = np.stack([self._mmap[i] for i in ids]).astype(np.float32)
        self._index.add(ids, vectors)

    # --- mutations ---------------------------------------------------------

    def add(
        self,
        ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        *,
        metadatas: Optional[Sequence[Optional[Dict[str, Any]]]] = None,
        documents: Optional[Sequence[Optional[str]]] = None,
    ) -> None:
        assert self._conn is not None and self._index is not None
        n = len(ids)
        if len(embeddings) != n:
            raise ValueError("ids and embeddings length mismatch")
        metadatas = metadatas or [None] * n
        documents = documents or [None] * n

        vectors = np.asarray(embeddings, dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[1] != self.dimension:
            raise ValueError(
                f"embeddings must be (N, {self.dimension}), got {vectors.shape}"
            )

        offsets: List[int] = []
        for i, vid in enumerate(ids):
            existing = self._conn.execute(
                "SELECT offset, deleted FROM vectors WHERE id = ?", (vid,)
            ).fetchone()
            if existing is not None:
                offset = int(existing["offset"])
                self._conn.execute(
                    "UPDATE vectors SET metadata = ?, document = ?, deleted = 0 WHERE id = ?",
                    (
                        json.dumps(metadatas[i]) if metadatas[i] is not None else None,
                        documents[i],
                        vid,
                    ),
                )
            else:
                offset = self._next_offset()
                self._conn.execute(
                    "INSERT INTO vectors(id, offset, metadata, document, deleted) VALUES (?,?,?,?,0)",
                    (
                        vid,
                        offset,
                        json.dumps(metadatas[i]) if metadatas[i] is not None else None,
                        documents[i],
                    ),
                )
            offsets.append(offset)

        max_needed = max(offsets) + 1
        self._ensure_capacity(max_needed)
        assert self._mmap is not None
        for i, offset in enumerate(offsets):
            self._mmap[offset] = vectors[i]
        self._mmap.flush()

        self._index.add(offsets, vectors)
        self._wal.append(
            "add",
            {"ids": list(ids), "count": n},
        )
        self.updated_at = time.time()
        self._write_config()
        self._conn.commit()

    def delete(self, ids: Sequence[str]) -> int:
        assert self._conn is not None and self._index is not None
        removed = 0
        offsets: List[int] = []
        for vid in ids:
            row = self._conn.execute(
                "SELECT offset FROM vectors WHERE id = ? AND deleted = 0", (vid,)
            ).fetchone()
            if row is None:
                continue
            offsets.append(int(row["offset"]))
            self._conn.execute(
                "UPDATE vectors SET deleted = 1 WHERE id = ?", (vid,)
            )
            removed += 1
        if offsets:
            self._index.remove(offsets)
            self._wal.append("delete", {"ids": list(ids)})
            self.updated_at = time.time()
            self._write_config()
            self._conn.commit()
        return removed

    def get(
        self,
        ids: Optional[Sequence[str]] = None,
        where: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        offset: int = 0,
        include_embeddings: bool = False,
    ) -> Dict[str, Any]:
        assert self._conn is not None
        if ids is not None:
            placeholders = ",".join("?" * len(ids))
            rows = self._conn.execute(
                f"SELECT * FROM vectors WHERE deleted = 0 AND id IN ({placeholders})",
                list(ids),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM vectors WHERE deleted = 0 ORDER BY offset"
            ).fetchall()

        out_ids: List[str] = []
        metadatas: List[Optional[Dict[str, Any]]] = []
        documents: List[Optional[str]] = []
        embeddings: List[List[float]] = []

        for row in rows:
            meta = json.loads(row["metadata"]) if row["metadata"] else None
            if where and not match_where(meta, where):
                continue
            out_ids.append(row["id"])
            metadatas.append(meta)
            documents.append(row["document"])
            if include_embeddings:
                self._ensure_capacity(int(row["offset"]) + 1)
                assert self._mmap is not None
                embeddings.append(self._mmap[int(row["offset"])].tolist())

        if offset:
            out_ids = out_ids[offset:]
            metadatas = metadatas[offset:]
            documents = documents[offset:]
            if include_embeddings:
                embeddings = embeddings[offset:]
        if limit is not None:
            out_ids = out_ids[:limit]
            metadatas = metadatas[:limit]
            documents = documents[:limit]
            if include_embeddings:
                embeddings = embeddings[:limit]

        result: Dict[str, Any] = {
            "ids": out_ids,
            "metadatas": metadatas,
            "documents": documents,
        }
        if include_embeddings:
            result["embeddings"] = embeddings
        return result

    def search(
        self,
        query_embeddings: Sequence[Sequence[float]],
        top_k: int = 10,
        where: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None,
        include_metadata: bool = True,
        include_documents: bool = True,
        include_embeddings: bool = False,
        include_distances: bool = True,
    ) -> Dict[str, Any]:
        assert self._conn is not None and self._index is not None
        rows = self._conn.execute(
            "SELECT id, offset, metadata, document FROM vectors WHERE deleted = 0"
        ).fetchall()
        rows_by_offset: Dict[int, Dict[str, Any]] = {}
        need_emb = include_embeddings
        if need_emb and rows:
            self._ensure_capacity(max(int(r["offset"]) for r in rows) + 1)
        for r in rows:
            entry: Dict[str, Any] = {
                "id": r["id"],
                "metadata": json.loads(r["metadata"]) if r["metadata"] else None,
                "document": r["document"],
                "deleted": False,
            }
            if need_emb:
                assert self._mmap is not None
                entry["embedding"] = self._mmap[int(r["offset"])].tolist()
            rows_by_offset[int(r["offset"])] = entry

        return search_collection(
            self._index,
            query_embeddings,
            top_k=top_k,
            where=where,
            score_threshold=score_threshold,
            rows_by_offset=rows_by_offset,
            include_metadata=include_metadata,
            include_documents=include_documents,
            include_embeddings=include_embeddings,
            include_distances=include_distances,
        )

    def count(self) -> int:
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT COUNT(*) AS c FROM vectors WHERE deleted = 0"
        ).fetchone()
        return int(row["c"])

    def stats(self) -> Dict[str, Any]:
        return {
            "uuid": self._uuid,
            "name": self.name,
            "dimension": self.dimension,
            "metric": self.metric,
            "index": self.index_kind,
            "count": self.count(),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def rename(self, new_name: str) -> None:
        from litechroma.storage.layout import safe_collection_name

        new_safe = safe_collection_name(new_name)
        new_dir = self.paths.root / "collections" / new_safe
        if new_dir.exists():
            raise ValueError(f"collection already exists: {new_name}")
        self.close()
        self.paths.dir.rename(new_dir)
        self.paths = CollectionPaths(self.paths.root, new_safe)
        self.name = new_safe
        self.updated_at = time.time()
        self._open()
        self._write_config()
