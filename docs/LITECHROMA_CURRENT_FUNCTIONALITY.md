# LiteChroma — Current Functionality

**As of:** 2026-07-10  
**Package version:** `1.0.0`  
**Primary engine:** pure-Python `litechroma/` (mmap vectors + SQLite metadata)

This document describes what works **today**. Phase docs under `docs/LITECHROMA_PHASE*.md` are historical design notes; prefer this file for product behavior.

---

## 1. Product identity

LiteChroma is a **local-only** vector database for RAG, agents, and personal apps. No Docker, Kubernetes, or cloud deploy path.

| Goal | Target |
|------|--------|
| Idle RAM | &lt; 75 MB (lite engine path) |
| Startup | &lt; 1 second |

**Two surfaces in this repo:**

| Surface | Role |
|---------|------|
| **`litechroma`** | Recommended. Pure-Python engine + optional FastAPI server |
| **`chromadb`** | Optional Chroma-compat tree (may need Rust/maturin). Still in-repo; not required for LiteClient |

`CloudClient` is removed from both surfaces (raises `RuntimeError`).

---

## 2. Install & run

### Requirements

| Item | Requirement |
|------|-------------|
| OS | Windows, macOS, Linux |
| Python | 3.9+ (3.12 recommended) |
| Disk | Local folder (default `./storage`) |
| Network | Not required for in-process library use |

### Library (minimum)

`numpy`, `PyYAML`, `pydantic` (+ `pydantic-settings` when using settings helpers)

### HTTP server

Also: `fastapi`, `uvicorn[standard]`, `bcrypt`, `httpx`, `orjson`, `typing_extensions`

### Recommended local run (no Rust build)

```bash
pip install numpy PyYAML pydantic pydantic-settings "uvicorn[standard]" fastapi bcrypt httpx orjson typing_extensions
```

```powershell
$env:PYTHONPATH = (Get-Location).Path
cp litechroma.yaml.example litechroma.yaml
python server.py
```

Default URL: **http://127.0.0.1:8000**

Entry points:

- `python server.py` → `litechroma.api.rest.main`
- Console script `litechroma-server` (when installed via packaging)

Optional: `pip install -e ".[server]"` may compile Rust via maturin; use the direct pip list above for the lite engine only.

---

## 3. Package layout (implemented)

```
litechroma/
├── api/            # LiteClient, Collection, FastAPI REST
├── storage/        # mmap vectors.bin + SQLite metadata.db
├── index/          # flat (always) + optional HNSW (hnswlib)
├── collections/    # CollectionManager
├── metadata/       # where-filter operators
├── wal/            # append-only wal.log (write-only today)
├── config/         # YAML settings
├── search/         # distance metrics + search orchestration
├── embeddings/     # plugin base (no default ONNX)
├── plugins/        # embedding / auth / quota / reranker stubs
└── utils/          # startup banner, RSS helper
```

---

## 4. On-disk layout

Per collection under `storage/collections/<safe_name>/`:

| File | Purpose | Durable? |
|------|---------|----------|
| `vectors.bin` | float32 embeddings, memory-mapped, growable | Yes |
| `metadata.db` | SQLite: id, offset, metadata JSON, document, deleted | Yes |
| `config.json` | uuid, name, dimension, metric, index, timestamps | Yes |
| `wal.log` | JSONL append on add/delete | Written; **not replayed on open** |
| `index.bin` | Path reserved for HNSW snapshot | **Not written by engine today** |

Indexes are rebuilt from SQLite + mmap when a collection is opened. Soft deletes mark rows; files are not compacted automatically.

---

## 5. Python API

```python
from litechroma import LiteClient

client = LiteClient("./storage")
col = client.create_collection("docs", dimension=384, metric="cosine", index="flat")
col.add(ids=["1"], embeddings=[[...]], documents=["hello"], metadatas=[{"k": "v"}])
hits = col.search(query_embeddings=[[...]], top_k=5, where={"k": "v"})
client.close()
```

### LiteClient

| Method | Behavior |
|--------|----------|
| `create_collection(name, dimension, metric=, index=)` | Create; fails if exists |
| `get_collection(name)` | Open existing |
| `get_or_create_collection(...)` | Get or create |
| `list_collections()` | Collection names |
| `delete_collection(name)` | Delete collection files |
| `rename_collection(name, new)` | Rename |
| `stats()` | DB-level statistics |
| `close()` / context manager | Release resources |

### Collection

| Method | Behavior |
|--------|----------|
| `add(ids, embeddings, metadatas=, documents=)` | Insert or **upsert by id** |
| `delete(ids)` | Soft-delete; returns count |
| `get(ids=, where=, limit=, offset=, include_embeddings=)` | Fetch rows |
| `search(query_embeddings, top_k=, where=, score_threshold=, include_*)` | Similarity search |
| `query(..., n_results=)` | Alias for `search` (`n_results` → `top_k`) |
| `count()` / `stats()` | Live count / collection info |

**Not implemented on Collection:** separate `update` / `upsert` / `peek` / `modify`, document `where_document`, server-side text embedding.

### Metrics

| Metric | Distance semantics |
|--------|-------------------|
| `cosine` | `1 − cosine_similarity` (lower is better) |
| `l2` | Squared Euclidean |
| `ip` | Negated inner product (lower is better) |

### Indexes

| Kind | Availability |
|------|----------------|
| `flat` | Always (numpy exact search) |
| `hnsw` | If `hnswlib` installed; otherwise falls back to flat |

Code default for `index.default` is `hnsw`; `litechroma.yaml.example` sets `flat`. Prefer setting `index.default` explicitly in YAML.

### Metadata filters (`where`)

Operators: `$eq` `$ne` `$gt` `$gte` `$lt` `$lte` `$in` `$nin` `$contains` `$starts_with` / `$startswith` `$ends_with` / `$endswith`, plus `$and` / `$or`.

Bare equality: `{"tag": "x"}` ≡ `$eq`.

---

## 6. REST API

Requires FastAPI + uvicorn. Auth helper `_check_api_key` exists but is **not wired to routes** — `security.api_key` in YAML is currently unused.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Liveness + uptime |
| GET | `/version` | `{ version, name }` |
| GET | `/stats` | DB stats + `memory_mb` |
| GET | `/collections` | List names |
| POST | `/collections` | Create (`name`, `dimension`, `metric`, `index`) |
| DELETE | `/collections/{name}` | Delete |
| PATCH | `/collections/{name}` | Rename (`{ "name": "new" }`) |
| POST / PUT | `/vectors` | Add / upsert (same handler) |
| DELETE | `/vectors` | Delete by ids |
| GET | `/vectors/{collection}/{id}` | Fetch one (includes embedding) |
| POST | `/search` | Similarity search |
| POST | `/backup` | `copytree` storage → destination |
| POST | `/restore` | Replace storage from source; reopens client |

**Create example**

```bash
curl -X POST http://127.0.0.1:8000/collections \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"docs\",\"dimension\":384,\"metric\":\"cosine\",\"index\":\"flat\"}"
```

**Search example**

```bash
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d "{\"collection\":\"docs\",\"query_embeddings\":[[0.1,0.2,0.3]],\"top_k\":5}"
```

No REST bulk `get` with filters or list-all-vectors endpoint beyond get-by-id.

---

## 7. Configuration

Load order: `litechroma.yaml` → `litechroma.yml` → `config.yaml` → defaults.

```yaml
server:
  host: 127.0.0.1
  port: 8000

storage:
  path: ./storage

index:
  default: flat   # example file; code default is hnsw if unset

logging:
  level: info

security:
  api_key:        # reserved; not enforced on HTTP routes yet
```

Startup banner logs version, port, collection count, and RSS.

---

## 8. Embeddings & plugins

- Engine stores **precomputed** float32 vectors only.
- No default ONNX / MiniLM in the lite path (keeps idle RAM low).
- `EmbeddingProvider` ABC + `register_embedding_plugin` / `get_embedding_plugin` exist.
- Auth / quota / reranker / document parsers / AI adapters are **interfaces or name lists only** (not shipped implementations).

Typical RAG flow: embed in your app → `add` → embed query → `search` → pass documents to an LLM.

---

## 9. What is not implemented (honest gaps)

| Area | Status |
|------|--------|
| WAL crash recovery / replay | Append only; durable state is SQLite + `vectors.bin` |
| Persist/load `index.bin` | Index rebuilt on open |
| HTTP `api_key` enforcement | Config field only |
| Built-in embedding models | Bring your own (optional chromadb `[onnx]` is separate) |
| IVF / PQ / DiskANN | Not implemented |
| float16 / int8 / binary vectors | float32 only |
| Hybrid / BM25 / sparse / rerank | Not in lite engine |
| Soft-delete compaction / vacuum | Soft delete only |
| Clustering / replication / sharding | Out of scope |
| Chroma Cloud | Removed |
| Slim Rust workspace / SegmentAPI quarantine | Still open (Phase 3c+) |

---

## 10. chromadb relationship

- Full `chromadb/` + large `rust/` tree remain in the monorepo.
- `from litechroma import …` re-exports Chroma clients **if** chromadb imports succeed.
- Removed from product focus: Docker/Compose, `go/`, `k8s/`, `deployments/`, examples/sample apps, Helm/Tilt/cloud deploy workflows.
- Still present (not lite-critical): `idl/`, `clients/`, distributed Rust crates.

For new work, use **`LiteClient`** or the LiteChroma REST server.

---

## 11. Testing & CI

| Test | Coverage |
|------|----------|
| `litechroma/test_engine.py` | CRUD, search, where, delete, rename, stats, persist/reload, metadata ops |
| PR workflow | pytest on that file + `compileall litechroma server.py` |

Not covered by smoke tests: REST routes, HNSW path, WAL semantics, backup/restore, API key.

```bash
python -m pytest litechroma/test_engine.py -q
```

---

## 12. Phase status (requirements tracker)

| Phase | Doc | Status |
|-------|-----|--------|
| 1 — Architecture analysis | [LITECHROMA_PHASE1_ARCHITECTURE.md](LITECHROMA_PHASE1_ARCHITECTURE.md) | **Complete** (historical; lite path superseded Rust-only north star) |
| 2 — Module layout | [LITECHROMA_PHASE2_LAYOUT.md](LITECHROMA_PHASE2_LAYOUT.md) | **Complete** |
| 3 — Removals | [LITECHROMA_PHASE3_REMOVALS.md](LITECHROMA_PHASE3_REMOVALS.md) | **Mostly complete**; 3c+ Rust slim still open |
| 4–12 — Engine & API | [LITECHROMA_PHASE4_12_ENGINE.md](LITECHROMA_PHASE4_12_ENGINE.md) | **Implemented** with gaps in §9 |
| Docker / cloud removal | [LITECHROMA_DOCKER_REMOVAL.md](LITECHROMA_DOCKER_REMOVAL.md) | **Complete** |

---

## 13. Related docs

- [README.md](../README.md) — quick start
- [DEVELOP.md](../DEVELOP.md) — local development
- [litechroma.yaml.example](../litechroma.yaml.example) — sample config
