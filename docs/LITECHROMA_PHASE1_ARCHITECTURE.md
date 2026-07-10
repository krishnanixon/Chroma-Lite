# LiteChroma Phase 1 — Architecture Analysis

**Source:** chroma-light-db (Chroma ~1.5.9 fork)  
**Target:** LiteChroma — lightweight, self-hosted vector DB for RAG / agents / SaaS  
**Goals:** `<75 MB` idle RAM, `<1 s` startup, single-node local / edge / 1GB VPS

---

## Executive summary

Local mode already runs through **Rust bindings** (`RustBindingsAPI` → SQLite + local HNSW). The repository is still a full **cloud/distributed monorepo**. Hitting LiteChroma budgets requires stripping cloud/distributed surfaces and making heavy dependencies (especially **onnxruntime**) optional—not a small refactor of the happy path alone.

**North-star local stack (keep):**

```
PersistentClient / EphemeralClient
  → chromadb.api.rust.RustBindingsAPI
    → rust/python_bindings
      → Frontend (LocalExecutor)
        → chroma-sqlite (chroma.sqlite3)
        → chroma-sysdb / chroma-log (Sqlite)
        → chroma-segment (local_hnsw + sqlite_metadata)
        → chroma-index (hnswlib)
```

---

## 1. Top-level structure

| Path | Purpose | LiteChroma |
|------|---------|------------|
| `chromadb/` | Python package: client API, FastAPI server, embeddings | KEEP (slim) |
| `rust/` | Core engine (~38 crates) | KEEP local crates only |
| `go/` | Distributed SysDB (Postgres, k8s) | REMOVE |
| `clients/` | JS/TS + thin Python clients | Out of core package |
| `docs/`, `examples/`, `sample_apps/` | Docs & demos | Out of runtime |
| `idl/` | Protobuf IDL | REMOVE (single-node) |
| `k8s/`, `deployments/` | Distributed / cloud deploy | REMOVE |
| `.github/` | Local CI only | SIMPLIFY (no Docker/Tilt) |

---

## 2. Python modules (`chromadb/`)

| Module | Verdict | Notes |
|--------|---------|-------|
| `api/` | KEEP / SIMPLIFY | Keep client + Rust shim; drop SegmentAPI path later |
| `auth/` | OPTIONAL | Thin token hook for server mode |
| `config.py` | SIMPLIFY | Drop distributed/quota/grpc knobs |
| `db/` | REMOVE (default path) | Logic lives in Rust sqlite/sysdb |
| `execution/` | KEEP expressions; REMOVE Python executors | Client DSL only |
| `ingest/` | REMOVE | Replaced by Rust log |
| `proto/` | REMOVE | gRPC / distributed |
| `quota/`, `rate_limit/` | REMOVE | Cloud/SaaS stubs |
| `segment/` | REMOVE Python impls | Superseded by Rust |
| `server/` | SIMPLIFY | Prefer Rust Axum binary; drop v1 dual surface |
| `telemetry/` | REMOVE / OPTIONAL | Product + OTel dominate weight |
| `utils/embedding_functions/` | PLUGIN extras | Default must not pull ONNX |
| `cli/` | SIMPLIFY | Or replace with Rust CLI |
| `migrations/` | KEEP | Schema source of truth |
| `logservice/` | REMOVE | Distributed |
| `experimental/` | REMOVE | |
| `test/` | Keep minimal smoke tests | |

Default API impl is already Rust (`chromadb/config.py`: `chroma_api_impl = "chromadb.api.rust.RustBindingsAPI"`).

---

## 3. Rust crates

### Essential (local single-node)

`python_bindings`, `frontend` / `frontend-core`, `segment`, `index` (HNSW), `sqlite`, `sysdb` (sqlite path), `log` (sqlite path), `types`, `api-types`, `error`, `config`, `system`, `distance`, `cache` (simplify), `cli`, `tracing` (feature-gate).

### Remove / exclude from lite build

`worker`, `blockstore`, `storage` (S3/GCS), `wal3`, `log-service`, `garbage_collector`, `s3heap*`, `rust-sysdb`, `spanner-migrations`, `memberlist`, `mdac`, `metering*`, `agent`, `foundation-api`, `jemalloc-pprof-server`, `load`, `benchmark`, `faults`, `js_bindings`.

---

## 4. Heavy dependencies

### Python — biggest idle/startup killers

| Dependency | Action |
|------------|--------|
| **onnxruntime** + **tokenizers** | OPTIONAL (`[onnx]` extra); not default |
| **opentelemetry-*** | OPTIONAL / remove default |
| **grpcio** | REMOVE for lite |
| **kubernetes** | REMOVE |
| **bcrypt** | OPTIONAL (auth) |
| **uvicorn** | OPTIONAL (server extra) |
| **numpy**, **pydantic**, **orjson**, **httpx** | KEEP |

### Rust

| Dependency | Action |
|------------|--------|
| **foyer** (cache) | SIMPLIFY → LRU/dashmap |
| **opentelemetry** / OTLP | Feature-gate |
| **tantivy** | OPTIONAL feature |
| **arrow** / **parquet** / **aws-sdk-s3** | REMOVE from lite graph |
| **tonic** / **prost** | REMOVE from lite |
| **hnswlib**, **sqlx** (sqlite) | KEEP |

---

## 5. Storage & indexing (today)

- **Root:** `Settings.persist_directory` (default `./chroma`)
- **Catalog / metadata / queue:** `{persist}/chroma.sqlite3`
- **Vector indexes:** `{persist}/{segment_uuid}/` (HNSW + metadata)

Segment types: SQLITE metadata, HNSW local memory/persisted; distributed/blockfile types are out of scope.

**Target layout (Phase 4):**

```
storage/collections/<name>/
  vectors.bin
  metadata.db
  config.json
  index.bin
  wal.log
```

---

## 6. API surface

| Keep | Remove / defer |
|------|----------------|
| Ephemeral / Persistent / Http clients | `CloudClient` |
| Collection CRUD, add/update/upsert/get/delete/query/count | Attached functions, fork (initially) |
| Health / version | Product telemetry |
| REST (v2 only) | API v1 dual surface |

---

## 7. Bottlenecks vs `<75 MB` / `<1 s`

1. Default EF → ONNX MiniLM (50–150MB+ when loaded)
2. Hard deps: grpcio, OTel OTLP, kubernetes
3. Rust cold start: new multi-thread Tokio runtime per bindings init; foyer + OTel cache
4. Eager package imports / 30+ embedding providers
5. Dual servers (FastAPI + Axum) and v1+v2
6. Index crate always compiles tantivy/SPANN/arrow paths
7. Transitive S3/object_store weight via storage/segment graph

Realistic idle budget is reachable **only if** onnx/otel/grpc/k8s are gone and the Rust link set is cut to local crates.

---

## 8. Duplicated / unused / experimental

- Dual local engines: Python `SegmentAPI` vs Rust (keep Rust)
- Dual HTTP: FastAPI vs Axum (prefer Rust binary)
- Go SysDB, k8s, cloud deployments, wal3/Spanner/S3 heap
- Embedding zoo (30+ providers) — plugins only
- Examples/docs/sample_apps — not in runtime package

---

## 9. Target module map

```
litechroma/
├── api/           # client, types, models, optional HTTP client
├── storage/       # sqlite + persist layout
├── index/         # HNSW (+ optional FTS later)
├── collections/   # create/get/add/query
├── metadata/      # where filters
├── wal/           # local sqlite log (not wal3)
├── config/        # slim settings
├── search/        # distance + query options
├── embeddings/    # plugin interface; no default onnx
├── plugins/       # onnx, server, otel, auth, AI providers
└── utils/         # distance, batching, directory
```

---

## 10. Removal priority (biggest wins first)

1. Make embeddings optional — remove onnx/tokenizers from default; no ONNX default EF
2. Purge Python distributed deps — grpcio, kubernetes, OTel exporters, proto, CloudClient
3. Delete non-runtime trees — go/, k8s/, deployments/, examples/ from product focus
4. Slim Rust workspace — exclude worker/wal3/S3/blockstore/cloud crates
5. Feature-gate index extras — HNSW-only default
6. Replace foyer OTel cache with minimal pool
7. Remove legacy Python SegmentAPI / db / ingest
8. Collapse server to one HTTP impl, v2 only
9. Startup path — shared Tokio runtime; lazy imports
10. Measure RSS and iterate

---

## Phase status

| Phase | Status |
|-------|--------|
| 1 — Analyze | **Complete** (this document) |
| 2 — Simplify architecture | In progress |
| 3 — Remove unnecessary features | Next |
| 4–18 | Planned per project brief |

---

## Compatibility note

LiteChroma prioritizes **resource budgets** over full Chroma Cloud / distributed parity. Where practical, collection CRUD and query semantics remain familiar; cloud-only and distributed APIs are intentionally dropped.
