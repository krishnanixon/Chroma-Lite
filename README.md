# LiteChroma

Lightweight, **local-only** vector database for RAG, AI agents, and personal apps.
Forked from [ChromaDB](https://github.com/chroma-core/chroma) and slimmed for a single machine.

No Docker, Kubernetes, or cloud deployment.

| Metric | Goal |
|--------|------|
| Idle RAM | **&lt; 75 MB** |
| Startup | **&lt; 1 second** |

---

## Requirements

| Item | Requirement |
|------|-------------|
| OS | Windows, macOS, or Linux |
| Python | **3.9+** (3.12 recommended) |
| Disk | Local folder for data (default `./storage`) |
| RAM | Low idle; grows with collection size |
| Network | Not required for library use |

### Python packages

**Library (minimum):** `numpy`, `PyYAML`, `pydantic`

**HTTP server:** also `fastapi`, `uvicorn`, `bcrypt`

---

## Setup

```bash
git clone <repo-url> chroma-light-db
cd chroma-light-db

python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate
```

### Recommended install (LiteChroma engine, no Rust)

`pip install -e ".[server]"` may try to compile Rust via maturin. For the lightweight engine, install Python deps directly:

```bash
pip install numpy PyYAML pydantic pydantic-settings "uvicorn[standard]" fastapi bcrypt httpx orjson typing_extensions
```

Then run with the repo on `PYTHONPATH` (Windows PowerShell):

```powershell
$env:PYTHONPATH = (Get-Location).Path
python server.py
```

### Optional full editable install

```bash
pip install -e ".[server]"   # needs Rust + maturin if bindings build
pip install -e ".[onnx]"     # optional ONNX MiniLM embeddings
pip install -e ".[otel]"     # optional OpenTelemetry
```

---

## Run the server

```bash
cp litechroma.yaml.example litechroma.yaml
python server.py
```

Default URL: **http://127.0.0.1:8000**

Check:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/version
```

---

## Use as a library

```python
from litechroma import LiteClient

client = LiteClient("./storage")

# dimension must match your embedding model (e.g. 384, 768, 1536)
col = client.create_collection(
    "docs",
    dimension=3,
    metric="cosine",  # cosine | l2 | ip
    index="flat",     # flat (always) | hnsw (needs hnswlib)
)

col.add(
    ids=["1", "2"],
    embeddings=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    documents=["hello", "world"],
    metadatas=[{"source": "a"}, {"source": "b"}],
)

results = col.search(
    query_embeddings=[[0.9, 0.1, 0.0]],
    top_k=2,
    where={"source": "a"},  # optional
)
print(results["ids"], results["distances"], results["documents"])

client.close()
```

### Client API

| Method | Description |
|--------|-------------|
| `create_collection(name, dimension, …)` | Create collection |
| `get_collection(name)` | Open existing |
| `get_or_create_collection(…)` | Get or create |
| `list_collections()` | List names |
| `delete_collection(name)` | Delete |
| `rename_collection(name, new)` | Rename |
| `stats()` | DB statistics |

### Collection API

| Method | Description |
|--------|-------------|
| `add(ids, embeddings, metadatas=, documents=)` | Insert / upsert by id |
| `delete(ids)` | Soft-delete vectors |
| `get(ids=, where=, limit=, offset=)` | Fetch |
| `search(query_embeddings, top_k=, where=, …)` | Similarity search |
| `query(…)` | Alias for `search` (`n_results` → `top_k`) |
| `count()` / `stats()` | Size / info |

### Distance metrics

- **cosine** — typical for text embeddings  
- **l2** — Euclidean  
- **ip** — inner product (lower distance = better in this engine)

### Indexes

- **flat** — exact search (numpy); always available  
- **hnsw** — approximate; requires `hnswlib`, else falls back to flat  

### Metadata filters (`where`)

```python
{"tag": "x"}
{"n": {"$gt": 3}}
{"s": {"$contains": "ell"}}
{"$and": [{"a": 1}, {"b": {"$in": ["x", "y"]}}]}
{"$or": [{"a": 1}, {"a": 2}]}
```

Operators: `$eq` `$ne` `$gt` `$gte` `$lt` `$lte` `$in` `$nin` `$contains` `$starts_with` `$ends_with`, plus `$and` / `$or`.

---

## REST API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Liveness |
| GET | `/version` | Version |
| GET | `/stats` | Statistics |
| GET / POST | `/collections` | List / create |
| DELETE / PATCH | `/collections/{name}` | Delete / rename |
| POST / PUT | `/vectors` | Add / upsert |
| DELETE | `/vectors` | Delete by IDs |
| GET | `/vectors/{collection}/{id}` | Fetch one |
| POST | `/search` | Similarity search |
| POST | `/backup` | Copy storage tree |
| POST | `/restore` | Restore from backup |

**Create collection**

```bash
curl -X POST http://127.0.0.1:8000/collections \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"docs\",\"dimension\":384,\"metric\":\"cosine\",\"index\":\"flat\"}"
```

**Search**

```bash
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d "{\"collection\":\"docs\",\"query_embeddings\":[[0.1,0.2,0.3]],\"top_k\":5}"
```

---

## Configuration

Copy `litechroma.yaml.example` → `litechroma.yaml`:

```yaml
server:
  host: 127.0.0.1
  port: 8000

storage:
  path: ./storage

index:
  default: flat

logging:
  level: info

security:
  api_key:          # reserved; not enforced on HTTP routes yet
```

---

## On-disk layout

```
storage/collections/<name>/
  vectors.bin    # float32, memory-mapped
  metadata.db    # SQLite (ids, metadata, documents)
  config.json    # uuid, dimension, metric, index
  index.bin
  wal.log
```

---

## Typical RAG flow

1. Chunk documents in your app.  
2. Embed chunks with **your** model (Ollama, OpenAI, Sentence Transformers, …).  
3. Store `(id, embedding, document, metadata)` in LiteChroma.  
4. Embed the user query the same way.  
5. Call `search` and pass returned documents to your LLM.

LiteChroma does **not** embed text by default (keeps memory low). Pass precomputed embeddings.

---

## Limitations

| Limitation | Detail |
|------------|--------|
| Single node | No clustering, replication, or sharding |
| Local only | No Docker / Kubernetes / cloud deploy |
| Bring your own embeddings | No default model unless you add `[onnx]` or a plugin |
| Fixed dimension | Set at collection create; cannot change later |
| float32 only | float16 / int8 / binary not implemented yet |
| Scale | `flat` is O(N); prefer HNSW + tuning for very large sets |
| Soft deletes | Rows marked deleted; files may not shrink immediately |
| No SaaS auth | Quotas / orgs / billing are stubs; `api_key` config not enforced yet |
| Dense search only | No hybrid BM25 / rerank yet |
| No Chroma Cloud | `CloudClient` is removed |

---

## What it is good for

- Local RAG prototypes and personal agents  
- Raspberry Pi, small VPS, or laptop  
- Bring-your-own embeddings  
- Simple in-process Python API or localhost REST  

---

## More docs

- [**Current functionality**](docs/LITECHROMA_CURRENT_FUNCTIONALITY.md) — what works today (start here)  
- [Phase 1 — architecture](docs/LITECHROMA_PHASE1_ARCHITECTURE.md)  
- [Phase 2 — module layout](docs/LITECHROMA_PHASE2_LAYOUT.md)  
- [Phase 3 — removals](docs/LITECHROMA_PHASE3_REMOVALS.md)  
- [Phases 4–12 — engine & API](docs/LITECHROMA_PHASE4_12_ENGINE.md)  
- [Docker / cloud removal](docs/LITECHROMA_DOCKER_REMOVAL.md)  
- [Local development](DEVELOP.md)  

## License

Apache 2.0 (same as upstream Chroma).
