"""LiteChroma — lightweight vector database for RAG, agents, and edge devices.

Two surfaces:

* ``litechroma`` engine — pure-Python storage (mmap vectors + SQLite metadata),
  designed for ``<75 MB`` idle RAM and ``<1 s`` startup.
* ``chromadb`` compat — re-exported for existing Chroma client code.

Prefer the LiteChroma engine for new deployments::

    from litechroma import LiteClient

    client = LiteClient("./storage")
    col = client.create_collection("docs", dimension=384)
    col.add(ids=["1"], embeddings=[[0.1, 0.2, ...]], documents=["hello"])
    hits = col.search(query_embeddings=[[0.1, 0.2, ...]], top_k=5)
"""

from __future__ import annotations

__version__ = "1.0.0"

from litechroma.api.client import Collection, LiteClient
from litechroma.config.settings import Settings, load_settings

# Chroma-compatible re-exports (optional heavy path)
try:
    from chromadb import (  # noqa: F401
        AdminClient,
        AsyncHttpClient,
        Client,
        EphemeralClient,
        HttpClient,
        PersistentClient,
        RustClient,
        configure,
        get_settings,
    )

    _HAS_CHROMADB = True
except Exception:  # pragma: no cover - bindings may be unavailable
    _HAS_CHROMADB = False


def CloudClient(*_args, **_kwargs):  # type: ignore[no-untyped-def]
    raise RuntimeError(
        "CloudClient is not available in LiteChroma. "
        "Use LiteClient(path=...) or HttpClient against a self-hosted server."
    )


__all__ = [
    "LiteClient",
    "Collection",
    "Settings",
    "load_settings",
    "__version__",
    "CloudClient",
]

if _HAS_CHROMADB:
    __all__ += [
        "PersistentClient",
        "EphemeralClient",
        "HttpClient",
        "AsyncHttpClient",
        "RustClient",
        "Client",
        "AdminClient",
        "configure",
        "get_settings",
    ]
