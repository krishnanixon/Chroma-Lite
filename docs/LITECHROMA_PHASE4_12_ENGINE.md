# LiteChroma Phases 4–12 — Engine & API

> **Status (2026-07-10):** **Implemented** in `litechroma/`. Gaps called out below (WAL replay, `index.bin` persist, API-key enforcement). Authoritative behavior: [LITECHROMA_CURRENT_FUNCTIONALITY.md](LITECHROMA_CURRENT_FUNCTIONALITY.md).

## Phase 4 — Storage — **Done**

Per-collection layout:

```
storage/collections/<name>/
  vectors.bin   # float32, memory-mapped, growable
  metadata.db   # SQLite: id, offset, metadata JSON, document, deleted
  config.json   # uuid, dimension, metric, index, timestamps
  index.bin     # reserved; engine rebuilds index on open (not persisted yet)
  wal.log       # append-only JSONL ops (written; not replayed on open)
```

Lazy capacity growth; vectors remapped only when needed. Soft deletes mark rows; no automatic compaction.

## Phase 5 — Collections — **Done**

`CollectionManager` supports create / get / delete / rename / stats.
Each collection tracks UUID, name, dimension, metric, index kind, created/updated.

## Phase 6 — Vectors — **Done**

`add` (upsert-by-id), `delete`, `get` with pagination + metadata filter.
Format: float32 only (float16 / int8 / binary reserved, not implemented).

## Phase 7 — Search — **Done**

Metrics: cosine, L2, inner product (all lower-distance-is-better in this engine).
Options: top_k, where, score_threshold, include metadata / documents / embeddings / distances.
`query(..., n_results=)` is a Chroma-compatible alias for `search`.

## Phase 8 — Index — **Done (flat + HNSW)**

- `flat` — always available (numpy)
- `hnsw` — via `hnswlib` when installed; otherwise falls back to flat
- IVF / PQ / DiskANN — **not implemented** (interfaces / future only)

## Phase 9 — Metadata filters — **Done**

`$eq` `$ne` `$gt` `$gte` `$lt` `$lte` `$in` `$nin` `$contains` `$starts_with` / `$startswith` `$ends_with` / `$endswith` plus `$and` / `$or`.

## Phase 10 — REST — **Done**

`litechroma-server` / `python server.py` (requires FastAPI + uvicorn):

| Method | Path |
|--------|------|
| POST/GET/DELETE/PATCH | `/collections` |
| POST/PUT/DELETE | `/vectors` |
| GET | `/vectors/{collection}/{id}` |
| POST | `/search` |
| GET | `/health` `/stats` `/version` |
| POST | `/backup` `/restore` |

**Note:** `security.api_key` is loaded but **not enforced** on routes yet.

## Phase 11 — Config — **Done**

`litechroma.yaml` (see `litechroma.yaml.example`):

```yaml
server: { host, port }
storage: { path }
index: { default }   # example uses flat; Settings code default is hnsw
logging: { level }
security: { api_key }  # reserved / unused on HTTP today
```

## Phase 12 — Logging — **Done**

Startup banner prints version, port, collection count, RSS — no verbose middleware logs by default.

## Known gaps vs original brief

| Item | Reality |
|------|---------|
| WAL recovery | Append-only; durable state is SQLite + `vectors.bin` |
| `index.bin` snapshots | Not written; HNSW rebuilt from store on open |
| API key auth | Helper present; routes do not call it |
| Embedding plugins | Registry/ABC only; no built-in providers in lite core |
| Advanced indexes | flat + optional HNSW only |
