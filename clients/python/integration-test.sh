#!/usr/bin/env bash
# Thin-client property tests against a local LiteChroma / Chroma HTTP server.
# Requires the server already running on localhost:8000 (python server.py).
# Docker is not used.

set -e

export CHROMA_PORT=8000

is_thin_client_py="clients/python/is_thin_client.py"
is_thin_client_target="chromadb/is_thin_client.py"

function cleanup {
  rm -f "$is_thin_client_target"
}

trap cleanup EXIT

export CHROMA_INTEGRATION_TEST_ONLY=1
export CHROMA_API_IMPL="chromadb.api.fastapi.FastAPI"
export CHROMA_SERVER_HOST=localhost
export CHROMA_SERVER_HTTP_PORT=8000
export CHROMA_SERVER_NOFILE=65535

echo "Expecting local server at http://localhost:${CHROMA_PORT}"
echo "Start it with: python server.py   (or chromadb FastAPI server)"

cp "$is_thin_client_py" "$is_thin_client_target"

python -m pytest 'chromadb/test/property/' \
  --ignore-glob 'chromadb/test/property/*persist.py' \
  --ignore 'chromadb/test/property/test_collections_with_database_tenant_overwrite.py'

export CHROMA_API_IMPL="chromadb.api.async_fastapi.AsyncFastAPI"

python -m pytest 'chromadb/test/property/' \
  --ignore-glob 'chromadb/test/property/*persist.py' \
  --ignore 'chromadb/test/property/test_collections_with_database_tenant_overwrite.py'
