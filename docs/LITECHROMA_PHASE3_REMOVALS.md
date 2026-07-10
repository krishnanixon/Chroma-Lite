# LiteChroma Phase 3 — Feature Removal Progress

## Completed

### Python dependency slim (default install)

| Package | Extra |
|---------|-------|
| onnxruntime, tokenizers | `[onnx]` |
| opentelemetry-* | `[otel]` |
| uvicorn, fastapi, bcrypt | `[server]` |
| grpcio, kubernetes | `[distributed]` |

### Default embedding path

`DefaultEmbeddingFunction` requires `[onnx]` or precomputed embeddings.

### Lazy embedding registry

`chromadb.utils.embedding_functions` no longer imports 30+ providers at import time.
Providers resolve on first attribute / registry access (`__getattr__` + lazy dict).

### Telemetry soft-import

OTel packages optional when granularity is `none`.

### CloudClient removed

`CloudClient(...)` raises `RuntimeError` with guidance to use `LiteClient` / `HttpClient`.

### Removed non-runtime trees

- `go/`, `k8s/`, `deployments/`, `examples/`, `sample_apps/`, `chromadb/experimental/`, `Tiltfile`
- **All Docker / Compose / Bake / container CI** (see [LITECHROMA_DOCKER_REMOVAL.md](LITECHROMA_DOCKER_REMOVAL.md))
- Helm release, cloud deploy, Tilt actions, container publish workflows
- `kubernetes` Python extra

## Still open (Phase 3c+)

1. Slim Rust `Cargo.toml` workspace (exclude worker/wal3/S3/blockstore).
2. Quarantine Python `SegmentAPI` / `segment/impl` / `db/impl`.
3. Feature-gate tantivy / SPANN in `chroma-index`.

## Performance expectation

| Change | Expected impact |
|--------|-----------------|
| No onnxruntime in default install | Avoids 50–150MB+ when EF unused |
| Lazy EF imports | Faster `import chromadb` / lower idle |
| No CloudClient | Smaller public surface |
| LiteChroma pure-Python engine | Path to &lt;75MB idle without Rust cdylib |
