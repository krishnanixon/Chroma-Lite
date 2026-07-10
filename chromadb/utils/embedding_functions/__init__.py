"""Embedding function registry — providers are lazy-loaded on first use.

LiteChroma keeps the default import path free of onnxruntime and the 30+
provider modules so idle RAM and startup stay low.
"""

from __future__ import annotations

from importlib import import_module
from typing import Any, Dict, Iterator, List, Optional, Set, Tuple, Type

from chromadb.api.types import (
    DefaultEmbeddingFunction,
    EmbeddingFunction,
    SparseEmbeddingFunction,
)
from chromadb.utils.embedding_functions.config_validation import (
    validate_embedding_function_config_is_safe,
)

# name -> (module_path, class_name)
_DENSE_REGISTRY: Dict[str, Tuple[str, str]] = {
    "cohere": (
        "chromadb.utils.embedding_functions.cohere_embedding_function",
        "CohereEmbeddingFunction",
    ),
    "openai": (
        "chromadb.utils.embedding_functions.openai_embedding_function",
        "OpenAIEmbeddingFunction",
    ),
    "huggingface": (
        "chromadb.utils.embedding_functions.huggingface_embedding_function",
        "HuggingFaceEmbeddingFunction",
    ),
    "huggingface_server": (
        "chromadb.utils.embedding_functions.huggingface_embedding_function",
        "HuggingFaceEmbeddingServer",
    ),
    "sentence_transformer": (
        "chromadb.utils.embedding_functions.sentence_transformer_embedding_function",
        "SentenceTransformerEmbeddingFunction",
    ),
    "google_palm": (
        "chromadb.utils.embedding_functions.google_embedding_function",
        "GooglePalmEmbeddingFunction",
    ),
    "google_generative_ai": (
        "chromadb.utils.embedding_functions.google_embedding_function",
        "GoogleGenerativeAiEmbeddingFunction",
    ),
    "google_vertex": (
        "chromadb.utils.embedding_functions.google_embedding_function",
        "GoogleVertexEmbeddingFunction",
    ),
    "google_gemini": (
        "chromadb.utils.embedding_functions.google_embedding_function",
        "GoogleGeminiEmbeddingFunction",
    ),
    "google_genai": (
        "chromadb.utils.embedding_functions.google_embedding_function",
        "GoogleGeminiEmbeddingFunction",
    ),
    "ollama": (
        "chromadb.utils.embedding_functions.ollama_embedding_function",
        "OllamaEmbeddingFunction",
    ),
    "instructor": (
        "chromadb.utils.embedding_functions.instructor_embedding_function",
        "InstructorEmbeddingFunction",
    ),
    "jina": (
        "chromadb.utils.embedding_functions.jina_embedding_function",
        "JinaEmbeddingFunction",
    ),
    "mistral": (
        "chromadb.utils.embedding_functions.mistral_embedding_function",
        "MistralEmbeddingFunction",
    ),
    "morph": (
        "chromadb.utils.embedding_functions.morph_embedding_function",
        "MorphEmbeddingFunction",
    ),
    "nomic": (
        "chromadb.utils.embedding_functions.nomic_embedding_function",
        "NomicEmbeddingFunction",
    ),
    "voyageai": (
        "chromadb.utils.embedding_functions.voyageai_embedding_function",
        "VoyageAIEmbeddingFunction",
    ),
    "onnx_mini_lm_l6_v2": (
        "chromadb.utils.embedding_functions.onnx_mini_lm_l6_v2",
        "ONNXMiniLM_L6_V2",
    ),
    "open_clip": (
        "chromadb.utils.embedding_functions.open_clip_embedding_function",
        "OpenCLIPEmbeddingFunction",
    ),
    "roboflow": (
        "chromadb.utils.embedding_functions.roboflow_embedding_function",
        "RoboflowEmbeddingFunction",
    ),
    "text2vec": (
        "chromadb.utils.embedding_functions.text2vec_embedding_function",
        "Text2VecEmbeddingFunction",
    ),
    "amazon_bedrock": (
        "chromadb.utils.embedding_functions.amazon_bedrock_embedding_function",
        "AmazonBedrockEmbeddingFunction",
    ),
    "chroma_langchain": (
        "chromadb.utils.embedding_functions.chroma_langchain_embedding_function",
        "ChromaLangchainEmbeddingFunction",
    ),
    "baseten": (
        "chromadb.utils.embedding_functions.baseten_embedding_function",
        "BasetenEmbeddingFunction",
    ),
    "default": ("chromadb.api.types", "DefaultEmbeddingFunction"),
    "cloudflare_workers_ai": (
        "chromadb.utils.embedding_functions.cloudflare_workers_ai_embedding_function",
        "CloudflareWorkersAIEmbeddingFunction",
    ),
    "together_ai": (
        "chromadb.utils.embedding_functions.together_ai_embedding_function",
        "TogetherAIEmbeddingFunction",
    ),
    "chroma-cloud-qwen": (
        "chromadb.utils.embedding_functions.chroma_cloud_qwen_embedding_function",
        "ChromaCloudQwenEmbeddingFunction",
    ),
    "perplexity": (
        "chromadb.utils.embedding_functions.perplexity_embedding_function",
        "PerplexityEmbeddingFunction",
    ),
}

_SPARSE_REGISTRY: Dict[str, Tuple[str, str]] = {
    "huggingface_sparse": (
        "chromadb.utils.embedding_functions.huggingface_sparse_embedding_function",
        "HuggingFaceSparseEmbeddingFunction",
    ),
    "fastembed_sparse": (
        "chromadb.utils.embedding_functions.fastembed_sparse_embedding_function",
        "FastembedSparseEmbeddingFunction",
    ),
    "bm25": (
        "chromadb.utils.embedding_functions.bm25_embedding_function",
        "Bm25EmbeddingFunction",
    ),
    "chroma-cloud-splade": (
        "chromadb.utils.embedding_functions.chroma_cloud_splade_embedding_function",
        "ChromaCloudSpladeEmbeddingFunction",
    ),
    "chroma_bm25": (
        "chromadb.utils.embedding_functions.chroma_bm25_embedding_function",
        "ChromaBm25EmbeddingFunction",
    ),
}

# Public class name -> (module_path, attr) for ``from ... import X`` / getattr
_CLASS_IMPORTS: Dict[str, Tuple[str, str]] = {
    "CohereEmbeddingFunction": _DENSE_REGISTRY["cohere"],
    "OpenAIEmbeddingFunction": _DENSE_REGISTRY["openai"],
    "HuggingFaceEmbeddingFunction": _DENSE_REGISTRY["huggingface"],
    "HuggingFaceEmbeddingServer": _DENSE_REGISTRY["huggingface_server"],
    "SentenceTransformerEmbeddingFunction": _DENSE_REGISTRY["sentence_transformer"],
    "GooglePalmEmbeddingFunction": _DENSE_REGISTRY["google_palm"],
    "GoogleGenerativeAiEmbeddingFunction": _DENSE_REGISTRY["google_generative_ai"],
    "GoogleVertexEmbeddingFunction": _DENSE_REGISTRY["google_vertex"],
    "GoogleGeminiEmbeddingFunction": _DENSE_REGISTRY["google_gemini"],
    "GoogleGenaiEmbeddingFunction": (
        "chromadb.utils.embedding_functions.google_embedding_function",
        "GoogleGenaiEmbeddingFunction",
    ),
    "OllamaEmbeddingFunction": _DENSE_REGISTRY["ollama"],
    "InstructorEmbeddingFunction": _DENSE_REGISTRY["instructor"],
    "JinaEmbeddingFunction": _DENSE_REGISTRY["jina"],
    "JinaQueryConfig": (
        "chromadb.utils.embedding_functions.jina_embedding_function",
        "JinaQueryConfig",
    ),
    "MistralEmbeddingFunction": _DENSE_REGISTRY["mistral"],
    "MorphEmbeddingFunction": _DENSE_REGISTRY["morph"],
    "NomicEmbeddingFunction": _DENSE_REGISTRY["nomic"],
    "NomicQueryConfig": (
        "chromadb.utils.embedding_functions.nomic_embedding_function",
        "NomicQueryConfig",
    ),
    "VoyageAIEmbeddingFunction": _DENSE_REGISTRY["voyageai"],
    "ONNXMiniLM_L6_V2": _DENSE_REGISTRY["onnx_mini_lm_l6_v2"],
    "OpenCLIPEmbeddingFunction": _DENSE_REGISTRY["open_clip"],
    "RoboflowEmbeddingFunction": _DENSE_REGISTRY["roboflow"],
    "Text2VecEmbeddingFunction": _DENSE_REGISTRY["text2vec"],
    "AmazonBedrockEmbeddingFunction": _DENSE_REGISTRY["amazon_bedrock"],
    "ChromaLangchainEmbeddingFunction": _DENSE_REGISTRY["chroma_langchain"],
    "BasetenEmbeddingFunction": _DENSE_REGISTRY["baseten"],
    "CloudflareWorkersAIEmbeddingFunction": _DENSE_REGISTRY["cloudflare_workers_ai"],
    "TogetherAIEmbeddingFunction": _DENSE_REGISTRY["together_ai"],
    "DefaultEmbeddingFunction": ("chromadb.api.types", "DefaultEmbeddingFunction"),
    "HuggingFaceSparseEmbeddingFunction": _SPARSE_REGISTRY["huggingface_sparse"],
    "FastembedSparseEmbeddingFunction": _SPARSE_REGISTRY["fastembed_sparse"],
    "Bm25EmbeddingFunction": _SPARSE_REGISTRY["bm25"],
    "ChromaCloudQwenEmbeddingFunction": _DENSE_REGISTRY["chroma-cloud-qwen"],
    "ChromaCloudSpladeEmbeddingFunction": _SPARSE_REGISTRY["chroma-cloud-splade"],
    "ChromaBm25EmbeddingFunction": _SPARSE_REGISTRY["chroma_bm25"],
    "PerplexityEmbeddingFunction": _DENSE_REGISTRY["perplexity"],
}

_all_classes: Set[str] = set(_CLASS_IMPORTS.keys())

_dense_cache: Dict[str, Type[EmbeddingFunction]] = {}  # type: ignore[type-arg]
_sparse_cache: Dict[str, Type[SparseEmbeddingFunction]] = {}  # type: ignore[type-arg]
_class_cache: Dict[str, Any] = {}


def _load(module_path: str, attr: str) -> Any:
    return getattr(import_module(module_path), attr)


def _resolve_dense(name: str) -> Type[EmbeddingFunction]:  # type: ignore[type-arg]
    if name in _dense_cache:
        return _dense_cache[name]
    if name == "default":
        _dense_cache[name] = DefaultEmbeddingFunction  # type: ignore[assignment]
        return DefaultEmbeddingFunction  # type: ignore[return-value]
    if name not in _DENSE_REGISTRY:
        raise KeyError(name)
    module_path, class_name = _DENSE_REGISTRY[name]
    cls = _load(module_path, class_name)
    _dense_cache[name] = cls
    return cls  # type: ignore[no-any-return]


def _resolve_sparse(name: str) -> Type[SparseEmbeddingFunction]:  # type: ignore[type-arg]
    if name in _sparse_cache:
        return _sparse_cache[name]
    if name not in _SPARSE_REGISTRY:
        raise KeyError(name)
    module_path, class_name = _SPARSE_REGISTRY[name]
    cls = _load(module_path, class_name)
    _sparse_cache[name] = cls
    return cls  # type: ignore[no-any-return]


class _LazyEmbeddingDict:
    """Dict-like registry that imports provider classes on first access."""

    def __init__(self, resolver, names: List[str]) -> None:  # type: ignore[no-untyped-def]
        self._resolver = resolver
        self._names = list(names)
        self._extra: Dict[str, Any] = {}

    def __getitem__(self, key: str) -> Any:
        if key in self._extra:
            return self._extra[key]
        return self._resolver(key)

    def __setitem__(self, key: str, value: Any) -> None:
        self._extra[key] = value
        if key not in self._names:
            self._names.append(key)

    def __contains__(self, key: object) -> bool:
        return key in self._extra or key in self._names

    def __iter__(self) -> Iterator[str]:
        seen: Set[str] = set()
        for name in list(self._names) + list(self._extra.keys()):
            if name not in seen:
                seen.add(name)
                yield name

    def keys(self) -> List[str]:
        return list(self)

    def values(self) -> List[Any]:
        return [self[k] for k in self]

    def items(self) -> List[Tuple[str, Any]]:
        return [(k, self[k]) for k in self]

    def get(self, key: str, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            return default

    def __len__(self) -> int:
        return len(set(self._names) | set(self._extra.keys()))


known_embedding_functions: Dict[str, Type[EmbeddingFunction]] = _LazyEmbeddingDict(  # type: ignore[assignment]
    _resolve_dense, list(_DENSE_REGISTRY.keys())
)
sparse_known_embedding_functions: Dict[str, Type[SparseEmbeddingFunction]] = (  # type: ignore[assignment]
    _LazyEmbeddingDict(_resolve_sparse, list(_SPARSE_REGISTRY.keys()))
)


def get_builtins() -> Set[str]:
    return set(_all_classes)


def register_embedding_function(ef_class=None):  # type: ignore[no-untyped-def]
    """Register a custom embedding function (decorator or direct call)."""

    def _register(cls):  # type: ignore[no-untyped-def]
        try:
            name = cls.name()
            known_embedding_functions[name] = cls
            _all_classes.add(cls.__name__)
            _class_cache[cls.__name__] = cls
        except Exception as e:
            raise ValueError(f"Failed to register embedding function: {e}") from e
        return cls

    if ef_class is not None:
        return _register(ef_class)
    return _register


def register_sparse_embedding_function(ef_class=None):  # type: ignore[no-untyped-def]
    """Register a custom sparse embedding function."""

    def _register(cls):  # type: ignore[no-untyped-def]
        try:
            name = cls.name()
            sparse_known_embedding_functions[name] = cls
            _all_classes.add(cls.__name__)
            _class_cache[cls.__name__] = cls
        except Exception as e:
            raise ValueError(f"Failed to register sparse embedding function: {e}") from e
        return cls

    if ef_class is not None:
        return _register(ef_class)
    return _register


def config_to_embedding_function(config: Dict[str, Any]) -> EmbeddingFunction:  # type: ignore[type-arg]
    """Convert a config dictionary to an embedding function."""
    if "name" not in config:
        raise ValueError("Config must contain a 'name' field.")

    name = config["name"]
    if name not in known_embedding_functions:
        raise ValueError(f"Unsupported embedding function: {name}")

    ef_config = config.get("config", {})
    cls = known_embedding_functions[name]
    if cls is None:
        raise ValueError(f"Unsupported embedding function: {name}")

    validate_embedding_function_config_is_safe(name, ef_config)
    return cls.build_from_config(ef_config)


def __getattr__(name: str) -> Any:
    if name in _class_cache:
        return _class_cache[name]
    if name in _CLASS_IMPORTS:
        module_path, attr = _CLASS_IMPORTS[name]
        obj = _load(module_path, attr)
        _class_cache[name] = obj
        return obj
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> List[str]:
    return sorted(set(__all__) | set(_CLASS_IMPORTS.keys()))


__all__ = [
    "EmbeddingFunction",
    "DefaultEmbeddingFunction",
    "CohereEmbeddingFunction",
    "OpenAIEmbeddingFunction",
    "BasetenEmbeddingFunction",
    "CloudflareWorkersAIEmbeddingFunction",
    "HuggingFaceEmbeddingFunction",
    "HuggingFaceEmbeddingServer",
    "SentenceTransformerEmbeddingFunction",
    "GooglePalmEmbeddingFunction",
    "GoogleGenerativeAiEmbeddingFunction",
    "GoogleVertexEmbeddingFunction",
    "GoogleGeminiEmbeddingFunction",
    "GoogleGenaiEmbeddingFunction",
    "OllamaEmbeddingFunction",
    "InstructorEmbeddingFunction",
    "JinaEmbeddingFunction",
    "JinaQueryConfig",
    "MistralEmbeddingFunction",
    "MorphEmbeddingFunction",
    "NomicEmbeddingFunction",
    "NomicQueryConfig",
    "VoyageAIEmbeddingFunction",
    "ONNXMiniLM_L6_V2",
    "OpenCLIPEmbeddingFunction",
    "RoboflowEmbeddingFunction",
    "Text2VecEmbeddingFunction",
    "AmazonBedrockEmbeddingFunction",
    "ChromaLangchainEmbeddingFunction",
    "TogetherAIEmbeddingFunction",
    "HuggingFaceSparseEmbeddingFunction",
    "FastembedSparseEmbeddingFunction",
    "Bm25EmbeddingFunction",
    "ChromaCloudQwenEmbeddingFunction",
    "ChromaCloudSpladeEmbeddingFunction",
    "ChromaBm25EmbeddingFunction",
    "PerplexityEmbeddingFunction",
    "register_embedding_function",
    "register_sparse_embedding_function",
    "config_to_embedding_function",
    "known_embedding_functions",
    "sparse_known_embedding_functions",
    "get_builtins",
]
