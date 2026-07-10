"""On-disk layout helpers for LiteChroma collections."""

from __future__ import annotations

import re
from pathlib import Path


_SAFE = re.compile(r"[^a-zA-Z0-9._-]+")


def safe_collection_name(name: str) -> str:
    cleaned = _SAFE.sub("_", name.strip())
    if not cleaned:
        raise ValueError("collection name must not be empty")
    return cleaned


class CollectionPaths:
    """
    storage/collections/<name>/
      vectors.bin
      metadata.db
      config.json
      index.bin
      wal.log
    """

    def __init__(self, root: Path, name: str) -> None:
        self.root = Path(root)
        self.name = safe_collection_name(name)
        self.dir = self.root / "collections" / self.name

    @property
    def vectors(self) -> Path:
        return self.dir / "vectors.bin"

    @property
    def metadata(self) -> Path:
        return self.dir / "metadata.db"

    @property
    def config(self) -> Path:
        return self.dir / "config.json"

    @property
    def index(self) -> Path:
        return self.dir / "index.bin"

    @property
    def wal(self) -> Path:
        return self.dir / "wal.log"

    def ensure(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
