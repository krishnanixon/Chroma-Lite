"""Plugin interfaces — embeddings, parsers, AI providers (stubs for later phases)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Protocol, Sequence


class EmbeddingProvider(ABC):
    """Optional embedding plugin — independent of the storage engine."""

    @abstractmethod
    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        ...

    @abstractmethod
    def name(self) -> str:
        ...


class DocumentParser(Protocol):
    def parse(self, path: str) -> str: ...


class Reranker(Protocol):
    def rerank(self, query: str, documents: Sequence[str], top_k: int) -> List[int]: ...


# Future extension points (Phase 15–17) — interfaces only.
class AuthProvider(Protocol):
    def authenticate(self, api_key: str) -> Dict[str, Any]: ...


class QuotaProvider(Protocol):
    def check(self, tenant: str, units: int) -> bool: ...


# Registry for optional plugins
_EMBEDDING_PLUGINS: Dict[str, EmbeddingProvider] = {}


def register_embedding_plugin(provider: EmbeddingProvider) -> None:
    _EMBEDDING_PLUGINS[provider.name()] = provider


def get_embedding_plugin(name: str) -> EmbeddingProvider:
    if name not in _EMBEDDING_PLUGINS:
        raise KeyError(f"embedding plugin not registered: {name}")
    return _EMBEDDING_PLUGINS[name]


# Prepared adapter names (not implemented in core)
AI_ADAPTERS = (
    "ollama",
    "openai",
    "gemini",
    "mistral",
    "claude",
    "llama_cpp",
    "sentence_transformers",
)

PARSER_PLUGINS = ("pdf", "docx", "html", "ocr", "crawler", "chunker")
