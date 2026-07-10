# LiteChroma — Docker & cloud infrastructure removal

> **Status (2026-07-10):** **Complete.** Container and cloud deploy surfaces are gone. Product behavior: [LITECHROMA_CURRENT_FUNCTIONALITY.md](LITECHROMA_CURRENT_FUNCTIONALITY.md).

LiteChroma is for **personal local use** only (venv + Python). All container and cloud deploy surfaces were removed.

## Deleted files (and why)

### Root Docker / Compose

| Path | Why removed |
|------|-------------|
| `Dockerfile` | Image build for Docker Hub / local containers |
| `Dockerfile.windows` | Windows container image |
| `.dockerignore` | Docker build context filter |
| `docker-bake.hcl` | Multi-service image bake (Docker Hub registry) |
| `docker-compose.yml` | Multi-service compose stack |
| `docker-compose.test.yml` | CI/test compose |
| `docker-compose.test-auth.yml` | Auth test compose |
| `docker-compose.server.example.yml` | Example server compose |
| `compose-env.linux` | Compose env for Linux CI |
| `compose-env.windows` | Compose env for Windows CI |

### Scripts & templates

| Path | Why removed |
|------|-------------|
| `bin/docker_entrypoint.sh` | Container entrypoint |
| `bin/docker_entrypoint.ps1` | Windows container entrypoint |
| `bin/templates/docker-compose.yml` | CloudFormation/compose template |
| `bin/generate_cloudformation.py` | AWS CloudFormation generator (compose-based) |
| `bin/templates/` (empty dir) | Only held docker-compose template |

### Rust / worker

| Path | Why removed |
|------|-------------|
| `rust/Dockerfile` | Service images (query, frontend, GC, …) |
| `rust/worker/.dockerignore` | Worker image context |
| `rust/frontend/sample_configs/docker_single_node.yaml` | Docker-oriented sample config |

### Docs / deploy guides

| Path | Why removed |
|------|-------------|
| `docs/mintlify/guides/deploy/` (entire tree) | Docker, AWS, Azure, GCP, observability deploy guides |

### GitHub Actions — Docker / Tilt / Helm / cloud

| Path | Why removed |
|------|-------------|
| `.github/actions/docker/` | Docker Hub login + buildx helper |
| `.github/actions/tilt/` | Tilt + local k8s test harness |
| `.github/actions/tilt-setup-prebuild/` | Prebuild bake for Tilt images |
| `.github/actions/export-tilt-logs/` | Collect Tilt/k8s logs |
| `.github/actions/build_service_images/` | Build distributed service images |
| `.github/actions/bandit-scan/Dockerfile` | Bandit ran inside Docker; action now uses pip |
| `.github/workflows/release-helm-chart.yml` | Publish Helm chart to ECR/GHCR |
| `.github/workflows/_deploy.yml` | Staging cloud deploy |
| `.github/workflows/_build_release_container.yml` | Publish container images |
| `.github/workflows/_build_release_service_images.yml` | Publish service images |
| `.github/workflows/nightly-tests.yml` | Nightly Docker/Tilt cluster tests |
| `.github/workflows/_rust-tests.yml` | Included k8s/Tilt/Docker integration matrix |
| `.github/workflows/_go-tests.yml` | Distributed Go/SysDB CI (containerized) |
| `.github/workflows/_check_spanner_migrations.yml` | Cloud Spanner CI |
| `.github/workflows/_python-tests.yml` | Heavy suite with Docker/Tilt cluster jobs |

## Rewritten (not deleted)

| Path | Change |
|------|--------|
| `README.md` | Clone → venv → pip → `python server.py` only |
| `DEVELOP.md` | Local venv; no Tilt/k8s |
| `RELEASE_PROCESS.md` | No DockerHub/GHCR |
| `.github/workflows/pr.yml` | LiteChroma engine tests only |
| `.github/workflows/release-chromadb.yml` | Optional PyPI; no images/deploy |
| `.github/actions/bandit-scan/action.yaml` | Composite + `pip install bandit` |
| `clients/python/integration-test.sh` | Expects local server, not compose |
| `clients/js/DEVELOP.md`, `clients/new-js/DEVELOP.md` | Local server instructions |
| `pyproject.toml` | Dropped `kubernetes` from extras |
| JS `package.json` files | Removed `testcontainers` dependency |

## Added

| Path | Purpose |
|------|---------|
| `server.py` | Local HTTP entrypoint (`python server.py`) |

## Intentionally left

- Mentions of “Docker” in docs that say it was **removed** (this file, README, DEVELOP).
- `pnpm-lock.yaml` may still list transitive `dockerode` until locks are regenerated; packages no longer declare `testcontainers`.
- Legacy Python modules under `chromadb/segment/impl/distributed/` (kubernetes client imports) remain as unused code paths; they are not required for LiteChroma local engine. Full deletion is a later Phase 3c cleanup.
- Cloud-oriented Rust crates (`wal3`, `s3heap`, …) remain in the monorepo tree but are out of the LiteChroma runtime path.

## Verify locally

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e ".[server]"
python -m pytest litechroma/test_engine.py -q
python server.py
```
