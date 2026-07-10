"""FastAPI OpenTelemetry instrumentation (optional).

Requires ``pip install 'litechroma[otel,server]'``.
"""

from typing import Any

try:
    from fastapi import FastAPI
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    _AVAILABLE = True
except ImportError:
    FastAPI = Any  # type: ignore[misc, assignment]
    FastAPIInstrumentor = None  # type: ignore[misc, assignment]
    _AVAILABLE = False


def instrument_fastapi(app: Any) -> None:
    if not _AVAILABLE:
        return
    FastAPIInstrumentor.instrument_app(app)
