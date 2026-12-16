"""System settings: retention, the watchman and the MCP switch, in ``system.json``.

Changed under Settings → Aufbewahrung, Wächter and Verbindungen; a fresh installation starts with
the defaults below.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, fields
from pathlib import Path

from .devices import WatchConfig
from .storage import Retention, clean_retention


class SystemStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def _raw(self) -> dict:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError, OSError):
            return {}
        return raw if isinstance(raw, dict) else {}

    def _write(self, raw: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    # -------------------------------------------------------------- retention

    def retention(self) -> Retention:
        raw = self._raw().get("retention")
        if not isinstance(raw, dict):
            return Retention()
        try:
            return clean_retention(raw)
        except (ValueError, TypeError):
            return Retention()

    def set_retention(self, changes: dict) -> Retention:
        with self._lock:
            raw = self._raw()
            merged = {**asdict(self.retention()), **{k: v for k, v in changes.items() if v is not None}}
            r = clean_retention(merged)
            raw["retention"] = asdict(r)
            self._write(raw)
            return r

    # -------------------------------------------------------------- watchman

    def watch(self) -> WatchConfig:
        raw = self._raw().get("watch") or {}
        known = {f.name for f in fields(WatchConfig)}
        return WatchConfig(**{k: v for k, v in raw.items() if k in known})

    def set_watch(self, changes: dict) -> WatchConfig:
        limits = {"battery": (1, 100), "silence_factor": (1.5, 50), "silence_min": (1, 10080), "regular_max": (60, 7 * 86400)}
        with self._lock:
            raw = self._raw()
            w = self.watch()
            for key, value in changes.items():
                if value is None or key not in WatchConfig.__dataclass_fields__:
                    continue
                if key in ("enabled", "notify"):
                    setattr(w, key, bool(value))
                elif key == "ignored":
                    setattr(w, key, [str(v)[:300] for v in value][:1000])
                else:
                    low, high = limits[key]
                    v = float(value) if key == "silence_factor" else int(value)
                    if not low <= v <= high:
                        raise ValueError(f"{key} must be between {low:g} and {high:g}")
                    setattr(w, key, v)
            raw["watch"] = asdict(w)
            self._write(raw)
            return w

    # -------------------------------------------------------------- switches

    @property
    def mcp(self) -> bool:
        return bool(self._raw().get("mcp", False))

    def set_mcp(self, on: bool) -> None:
        with self._lock:
            raw = self._raw()
            raw["mcp"] = bool(on)
            self._write(raw)

    def public(self) -> dict:
        return {"mcp": self.mcp, "retention": asdict(self.retention()), "watch": asdict(self.watch())}
