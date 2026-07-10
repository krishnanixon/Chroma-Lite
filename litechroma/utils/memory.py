"""Process memory helpers."""

from __future__ import annotations

import os


def rss_mb() -> float:
    """Best-effort resident set size in megabytes."""
    try:
        import resource

        # ru_maxrss is KB on Linux, bytes on macOS — normalize roughly
        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if os.name == "posix" and sys_platform_is_darwin():
            return usage / (1024 * 1024)
        return usage / 1024.0
    except Exception:
        pass
    try:
        import psutil  # type: ignore

        return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)
    except Exception:
        return 0.0


def sys_platform_is_darwin() -> bool:
    import sys

    return sys.platform == "darwin"
