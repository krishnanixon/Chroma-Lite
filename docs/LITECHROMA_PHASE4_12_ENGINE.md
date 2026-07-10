# LiteChroma Phases 4–12 — Engine & API

## Phase 4 — Storage

Per-collection layout:

```
storage/collections/<name>/
  vectors.bin   # float32, memory-mapped, growable
  metadata.db   # SQLite: id, offset, metadata JSON, document, deleted
  config.json   # uuid, dimension, metric, index, timestamps
  index.bin     # HNSW snapshot when available; flat uses marker
  wal.log       # append-only JSONL ops
```

Lazy capacity growth; vectors remapped only when needed.

## Phase 5 — Collections

`CollectionManager` supports create / get / delete / rename / stats.
Each collection tracks UUID, name, dimension, metric, index kind, created/updated.

## Phase 6 — Vectors

`add` (upsert-by-id), `delete`, `get` with pagination + metadata filter.
Format: float32 (float16 / int8 / binary reserved).

## Phase 7 — Search

Metrics: cosine, L2, inner product.
Options: top_k, where, score_threshold, include metadata / documents / embeddings / distances.

## Phase 8 — Index

- `flat` — always available (numpy)
- `hnsw` — via `hnswlib` when installed; otherwise falls back to flat
- Interfaces ready for IVF / PQ / DiskANN later (`create_index`)

## Phase 9 — Metadata filters

`$eq` `$ne` `$gt` `$gte` `$lt` `$lte` `$in` `$nin` `$contains` `$starts_with` `$ends_with` plus `$and` / `$or`.

## Phase 10 — REST

`litechroma-server` (requires `[server]`):

| Method | Path |
|--------|------|
| POST/GET/DELETE/PATCH | `/collections` |
| POST/PUT/DELETE | `/vectors` |
| GET | `/vectors/{collection}/{id}` |
| POST | `/search` |
| GET | `/health` `/stats` `/version` |
| POST | `/backup` `/restore` |

## Phase 11 — Config

`litechroma.yaml` (see `litechroma.yaml.example`):

```yaml
server: { host, port }
storage: { path }
index: { default }
logging: { level }
security: { api_key }
```

## Phase 12 — Logging

Startup banner prints version, port, collection count, RSS — no verbose middleware logs by default.
