"""Collection manager — create / list / delete / rename / stats."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, List, Optional

from litechroma.storage.engine import CollectionStore
from litechroma.storage.layout import safe_collection_name


class CollectionManager:
    def __init__(self, root: str | Path, default_index: str = "hnsw") -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "collections").mkdir(exist_ok=True)
        self.default_index = default_index
        self._open: Dict[str, CollectionStore] = {}

    def list_names(self) -> List[str]:
        base = self.root / "collections"
        if not base.exists():
            return []
        return sorted(
            p.name for p in base.iterdir() if p.is_dir() and (p / "config.json").exists()
        )

    def create(
        self,
        name: str,
        dimension: int,
        metric: str = "cosine",
        index: Optional[str] = None,
    ) -> CollectionStore:
        safe = safe_collection_name(name)
        if safe in self.list_names():
            raise ValueError(f"collection already exists: {name}")
        store = CollectionStore(
            self.root,
            safe,
            dimension=dimension,
            metric=metric,
            index_kind=index or self.default_index,
            create=True,
        )
        self._open[safe] = store
        return store

    def get(self, name: str) -> CollectionStore:
        safe = safe_collection_name(name)
        if safe in self._open:
            return self._open[safe]
        store = CollectionStore(self.root, safe)
        self._open[safe] = store
        return store

    def delete(self, name: str) -> None:
        safe = safe_collection_name(name)
        if safe in self._open:
            self._open[safe].close()
            del self._open[safe]
        path = self.root / "collections" / safe
        if not path.exists():
            raise FileNotFoundError(f"collection not found: {name}")
        shutil.rmtree(path)

    def rename(self, name: str, new_name: str) -> CollectionStore:
        store = self.get(name)
        old = store.name
        store.rename(new_name)
        self._open.pop(old, None)
        self._open[store.name] = store
        return store

    def stats(self) -> Dict[str, object]:
        names = self.list_names()
        collections = []
        total = 0
        for n in names:
            s = self.get(n).stats()
            collections.append(s)
            total += int(s["count"])
        return {
            "collections": len(names),
            "vectors": total,
            "details": collections,
        }

    def close(self) -> None:
        for store in self._open.values():
            store.close()
        self._open.clear()
