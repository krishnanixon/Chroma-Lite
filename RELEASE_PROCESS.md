## Release Process (local / optional PyPI)

LiteChroma is intended for personal local use. There is **no** DockerHub, GHCR, Helm, or cloud deploy.

### Optional version bump

1. Update `__version__` in `chromadb/__init__.py` and `litechroma/__init__.py` if needed.
2. Tag and push only if you publish to PyPI:

```bash
git tag A.B.C
git push origin A.B.C
```

3. The release workflow runs LiteChroma engine tests and may publish to PyPI when secrets are configured.

### Local install (usual path)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[server]"
python server.py
```
