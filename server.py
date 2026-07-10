"""Run LiteChroma HTTP server locally (no Docker).

Usage::

    python -m venv .venv
    .venv\\Scripts\\activate          # Windows
    # source .venv/bin/activate      # macOS / Linux
    pip install -e ".[server]"
    python server.py
"""

from __future__ import annotations


def main() -> None:
    from litechroma.api.rest import main as run_server

    run_server()


if __name__ == "__main__":
    main()
