# LiteChroma Phase 2 — Module Layout

Public package: **`litechroma/`** (single-responsibility modules).

```
litechroma/
├── api/            # LiteClient, Collection, REST (FastAPI)
├── storage/        # mmap vectors.bin + SQLite metadata.db layout
├── index/          # flat + optional HNSW (hnswlib)
├── collections/    # CollectionManager
├── metadata/       # where-filter operators
├── wal/            # append-only wal.log
├── config/         # YAML settings (server/storage/index/logging/security)
├── search/         # distance + search orchestration
├── embeddings/     # plugin base (no default ONNX)
├── plugins/        # auth / RAG / AI adapter interfaces (stubs)
└── utils/          # logging banner, RSS helper
```

`chromadb/` remains the Chroma-compat implementation (Rust bindings + slimmed Python).

## Rules

1. One responsibility per module.
2. Storage engine must not depend on embedding providers.
3. Auth / billing / RAG helpers are interfaces only until later phases.
4. Prefer composition; Lite engine is pure Python for edge / 1GB VPS.

## Done

- Package skeleton and public `LiteClient` API
- Lazy embedding provider registry in `chromadb.utils.embedding_functions`
- `CloudClient` stubbed out of LiteChroma
