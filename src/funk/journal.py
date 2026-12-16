"""What the app (or somebody) changed, so that it can be taken back: moves, sorting, followed addresses.

One line of JSON per change in ``journal.jsonl``; the newest 2000 are kept.
"""

from __future__ import annotations

import json
import secrets
import threading
import time
from pathlib import Path

KEEP = 2000


class Journal:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()

    def _read(self) -> list[dict]:
        if not self.path.exists():
            return []
        entries = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
        return entries

    def _write(self, entries: list[dict]) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries[-KEEP:]), encoding="utf-8")
        tmp.replace(self.path)

    def add(self, action: str, link, *, by: str, before: dict, after: dict) -> dict:
        entry = {"id": secrets.token_hex(6), "ts": time.time(), "action": action, "link": link.id,
                 "title": link.name, "area": link.area, "by": by, "before": before, "after": after, "undone": False}
        with self.lock:
            entries = self._read()
            entries.append(entry)
            self._write(entries)
        return entry

    def list(self, areas: list[str] | None = None, limit: int = 100, since: float = 0) -> list[dict]:
        with self.lock:
            entries = self._read()
        if areas is not None:
            entries = [e for e in entries if e.get("area") in areas or e["after"].get("area") in areas]
        return [e for e in reversed(entries) if e["ts"] >= since][:limit]

    def get(self, entry_id: str) -> dict | None:
        with self.lock:
            return next((e for e in self._read() if e["id"] == entry_id), None)

    def mark_undone(self, entry_id: str) -> None:
        with self.lock:
            entries = self._read()
            for entry in entries:
                if entry["id"] == entry_id:
                    entry["undone"] = True
            self._write(entries)
