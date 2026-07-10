"""Embeddings package."""

from litechroma.embeddings.base import (
    EmbeddingProvider,
    get_embedding_plugin,
    register_embedding_plugin,
)

__all__ = [
    "EmbeddingProvider",
    "register_embedding_plugin",
    "get_embedding_plugin",
]
