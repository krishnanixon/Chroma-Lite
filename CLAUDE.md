# LiteChroma Codebase Guidelines

## Local-only project

LiteChroma is for personal local use. Do **not** introduce Docker, Compose,
Kubernetes, Helm, Tilt, or cloud deploy configs.

Run locally:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[server]"
python server.py
```

Engine tests: `python -m pytest litechroma/test_engine.py -q`

## Commit Message Style

Use the `[TYPE](scope): Description` format:

```
[ENH](rust-client): Add retry middleware
[BUG](rust-client): Fix connection timeout on retry
[TST](gc): Add MCMR hard delete integration test
[DOC](api): Update embeddings endpoint docs
[CHORE](deps): Bump reqwest to 0.13
```

Common types: `ENH` (feature/enhancement), `BUG` (fix), `TST` (test), `DOC`
(docs), `CHORE` (maintenance/refactor), `BLD` (build system changes).

### 50/72 Rule

- **Subject line: ≤ 50 characters.**
- **Blank line** between subject and body.
- **Body lines: wrap at 72 characters.**
- **Imperative mood** in the subject.
- **Body explains what and why**, not how.
