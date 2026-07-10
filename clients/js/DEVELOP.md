# Development notes (JS clients)

Run a **local** LiteChroma / Chroma server (no Docker):

```bash
# from repo root
python -m venv .venv
source .venv/bin/activate
pip install -e ".[server]"
python server.py
```

Set `ALLOW_RESET=True` in the server environment if your tests call reset.

Then from this client package:

```bash
pnpm install
pnpm test:run   # against localhost:8000
```

Do not start Docker backends — container workflows were removed from LiteChroma.
