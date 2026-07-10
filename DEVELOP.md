# Development (local only)

LiteChroma is for personal local use. No Docker, Tilt, Helm, or Kubernetes.

For what the engine supports today, see [docs/LITECHROMA_CURRENT_FUNCTIONALITY.md](docs/LITECHROMA_CURRENT_FUNCTIONALITY.md).

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[server]"
pip install -r requirements_dev.txt   # optional: pytest, pre-commit, etc.
pre-commit install                    # optional
```

## Run

```bash
cp litechroma.yaml.example litechroma.yaml
python server.py
```

Library usage:

```python
from litechroma import LiteClient
client = LiteClient("./storage")
```

## Tests

```bash
# LiteChroma engine (no Rust / ONNX)
python -m pytest litechroma/test_engine.py -q

# Or without pytest:
python -c "from litechroma.test_engine import *; test_metadata_ops(); test_lite_engine_crud_and_search(); test_persist_reload(); print('ok')"
```

## Optional Chroma Rust bindings

```bash
pip install -e .
# Requires a Rust toolchain + maturin for full chromadb bindings.
```

Do not use Docker, `tilt up`, or cluster manifests — those paths were removed.
