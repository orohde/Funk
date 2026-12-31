"""System settings: retention, the watchman and the MCP switch, in ``system.json``.

Changed under Settings → Aufbewahrung, Wächter and Verbindungen; a fresh installation starts with
the defaults below. A damaged file is no fresh installation: reading it raises
:class:`~fundament.files.DamagedFile` and nothing is written. The defaults would keep messages for a
shorter time than somebody decided, and what is thinned out does not come back.
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from fundament.files import DamagedFile, judging, lock_for, read_json, typed, write_json

from .devices import WatchConfig
from .storage import Retention, clean_retention


class SystemStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = lock_for(path)

    def _raw(self) -> dict:
        raw = read_json(self.path) or {}
        for key, kind in (("retention", dict), ("watch", dict), ("mcp", bool)):
            if key in raw and not isinstance(raw[key], kind):
                raise DamagedFile(self.path, f"wrong value for {key}")
        return raw

    def _write(self, raw: dict) -> None:
        write_json(self.path, raw)

    # -------------------------------------------------------------- retention

    def retention(self) -> Retention:
        raw = self._raw().get("retention", {})
        with judging(self.path):
            return clean_retention(raw)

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
        return typed(WatchConfig, self._raw().get("watch", {}), self.path)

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
        return self._raw().get("mcp", False)

    def set_mcp(self, on: bool) -> None:
        with self._lock:
            raw = self._raw()
            raw["mcp"] = bool(on)
            self._write(raw)

    def public(self) -> dict:
        return {"mcp": self.mcp, "retention": asdict(self.retention()), "watch": asdict(self.watch())}
