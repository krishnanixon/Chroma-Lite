"""Plugins package — extension points only."""

from litechroma.plugins.interfaces import (
    AI_ADAPTERS,
    PARSER_PLUGINS,
    AuthProvider,
    DocumentParser,
    EmbeddingProvider,
    QuotaProvider,
    Reranker,
    get_embedding_plugin,
    register_embedding_plugin,
)

__all__ = [
    "EmbeddingProvider",
    "DocumentParser",
    "Reranker",
    "AuthProvider",
    "QuotaProvider",
    "register_embedding_plugin",
    "get_embedding_plugin",
    "AI_ADAPTERS",
    "PARSER_PLUGINS",
]
