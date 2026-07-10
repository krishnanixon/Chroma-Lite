"""Minimal startup logging for LiteChroma."""

from __future__ import annotations

import logging
import sys


def configure_logging(level: str = "info") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
        stream=sys.stdout,
        force=True,
    )


def startup_banner(
    *,
    version: str,
    port: int,
    collections: int,
    memory_mb: float,
) -> None:
    lines = [
        f"LiteChroma v{version}",
        "",
        "Loading Collections...",
        "Loading Indexes...",
        "Storage Ready",
        "",
        "Server Started",
        f"Port : {port}",
        f"Collections : {collections}",
        f"Memory : {memory_mb:.0f} MB",
        "",
        "Ready",
    ]
    print("\n".join(lines), flush=True)
