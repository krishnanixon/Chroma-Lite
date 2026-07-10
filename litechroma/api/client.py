"""Python client for the LiteChroma engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

from litechroma.collections.manager import CollectionManager
from litechroma.config.settings import Settings, load_settings


class Collection:
    def __init__(self, store: Any) -> None:
        self._store = store

    @property
    def name(self) -> str:
        return self._store.name

    @property
    def id(self) -> str:
        return self._store._uuid

    def add(
        self,
        ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        metadatas: Optional[Sequence[Optional[Dict[str, Any]]]] = None,
        documents: Optional[Sequence[Optional[str]]] = None,
    ) -> None:
        self._store.add(ids, embeddings, metadatas=metadatas, documents=documents)

    def delete(self, ids: Sequence[str]) -> int:
        return self._store.delete(ids)

    def get(
        self,
        ids: Optional[Sequence[str]] = None,
        where: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        offset: int = 0,
        include_embeddings: bool = False,
    ) -> Dict[str, Any]:
        return self._store.get(
            ids=ids,
            where=where,
            limit=limit,
            offset=offset,
            include_embeddings=include_embeddings,
        )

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
        return self._store.search(
            query_embeddings,
            top_k=top_k,
            where=where,
            score_threshold=score_threshold,
            include_metadata=include_metadata,
            include_documents=include_documents,
            include_embeddings=include_embeddings,
            include_distances=include_distances,
        )

    # Chroma-compatible alias
    def query(self, query_embeddings: Sequence[Sequence[float]], n_results: int = 10, **kwargs: Any) -> Dict[str, Any]:
        return self.search(query_embeddings, top_k=n_results, **kwargs)

    def count(self) -> int:
        return self._store.count()

    def stats(self) -> Dict[str, Any]:
        return self._store.stats()


class LiteClient:
    """Local LiteChroma client (mmap + SQLite, no cloud)."""

    def __init__(
        self,
        path: Union[str, Path] = "./storage",
        settings: Optional[Settings] = None,
    ) -> None:
        self.settings = settings or load_settings()
        self.path = Path(path)
        self._manager = CollectionManager(
            self.path, default_index=self.settings.index.default
        )

    def create_collection(
        self,
        name: str,
        dimension: int,
        metric: str = "cosine",
        index: Optional[str] = None,
    ) -> Collection:
        return Collection(
            self._manager.create(name, dimension, metric=metric, index=index)
        )

    def get_collection(self, name: str) -> Collection:
        return Collection(self._manager.get(name))

    def get_or_create_collection(
        self,
        name: str,
        dimension: int,
        metric: str = "cosine",
        index: Optional[str] = None,
    ) -> Collection:
        try:
            return self.get_collection(name)
        except FileNotFoundError:
            return self.create_collection(
                name, dimension, metric=metric, index=index
            )

    def list_collections(self) -> List[str]:
        return self._manager.list_names()

    def delete_collection(self, name: str) -> None:
        self._manager.delete(name)

    def rename_collection(self, name: str, new_name: str) -> Collection:
        return Collection(self._manager.rename(name, new_name))

    def stats(self) -> Dict[str, Any]:
        return self._manager.stats()  # type: ignore[return-value]

    def close(self) -> None:
        self._manager.close()

    def __enter__(self) -> "LiteClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
