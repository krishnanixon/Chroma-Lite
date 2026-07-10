"""LiteChroma configuration — minimal knobs, sensible defaults."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


@dataclass
class ServerConfig:
    host: str = "127.0.0.1"
    port: int = 8000


@dataclass
class StorageConfig:
    path: str = "./storage"


@dataclass
class IndexConfig:
    default: str = "hnsw"  # hnsw | flat


@dataclass
class LoggingConfig:
    level: str = "info"


@dataclass
class SecurityConfig:
    api_key: Optional[str] = None


@dataclass
class Settings:
    server: ServerConfig = field(default_factory=ServerConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    index: IndexConfig = field(default_factory=IndexConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Settings":
        server = ServerConfig(**(data.get("server") or {}))
        storage = StorageConfig(**(data.get("storage") or {}))
        index = IndexConfig(**(data.get("index") or {}))
        logging = LoggingConfig(**(data.get("logging") or {}))
        security = SecurityConfig(**(data.get("security") or {}))
        return cls(
            server=server,
            storage=storage,
            index=index,
            logging=logging,
            security=security,
        )


def load_settings(path: Optional[str] = None) -> Settings:
    """Load settings from YAML, or return defaults."""
    if path is None:
        for candidate in ("litechroma.yaml", "litechroma.yml", "config.yaml"):
            if Path(candidate).is_file():
                path = candidate
                break
    if path is None or not Path(path).is_file():
        return Settings()
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return Settings.from_dict(data)
