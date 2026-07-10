"""Append-only write-ahead log for crash recovery hints."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List


class Wal:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.touch()

    def append(self, op: str, payload: Dict[str, Any]) -> None:
        record = {"ts": time.time(), "op": op, "payload": payload}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, separators=(",", ":")) + "\n")

    def read_all(self) -> List[Dict[str, Any]]:
        if not self.path.exists() or self.path.stat().st_size == 0:
            return []
        out: List[Dict[str, Any]] = []
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def truncate(self) -> None:
        self.path.write_text("", encoding="utf-8")

    def append_batch(self, op: str, payloads: Iterable[Dict[str, Any]]) -> None:
        with open(self.path, "a", encoding="utf-8") as f:
            for payload in payloads:
                record = {"ts": time.time(), "op": op, "payload": payload}
                f.write(json.dumps(record, separators=(",", ":")) + "\n")
