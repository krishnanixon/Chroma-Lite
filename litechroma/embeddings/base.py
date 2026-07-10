"""Embedding plugin base (storage-independent)."""

from litechroma.plugins.interfaces import (
    EmbeddingProvider,
    get_embedding_plugin,
    register_embedding_plugin,
)

__all__ = [
    "EmbeddingProvider",
    "register_embedding_plugin",
    "get_embedding_plugin",
]
