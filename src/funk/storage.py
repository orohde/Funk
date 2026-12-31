"""What Funk! keeps of the messages, and for how long.

Three layers, each in SQLite:

* ``raw/JJJJ-MM-TT.db`` – every message as it came, one file per day. Keeping a day means keeping
  its file; forgetting it means deleting the file, which is quick and leaves nothing behind.
* ``series.db`` – only the numbers (temperature, battery, link quality …), as averages over a few
  minutes. Small enough to keep for a year.
* ``state.db`` – per topic the last message and how often it speaks. The watchman needs it, and the
  tree is there again at once after a restart.

Exceptions per topic pattern (MQTT wildcards ``+`` and ``#``) keep chatty topics shorter or not at all.
"""

from __future__ import annotations

import json
import logging
import math
import os
import queue
import sqlite3
import threading
import time
import zlib
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from fundament.files import DamagedFile

log = logging.getLogger("funk.storage")

MAX_PAYLOAD = 256 * 1024          # larger payloads are cut (camera snapshots and the like)
COMPRESS_FROM = 200               # bytes; shorter payloads are not worth it
MAX_FIELDS = 40                   # numeric fields taken from one JSON payload
BUCKETS = (60, 300, 900, 3600)    # allowed widths of the averages in seconds


def topic_matches(pattern: str, topic: str) -> bool:
    """MQTT topic filter: ``+`` one level, ``#`` the rest (also nothing)."""
    if pattern in ("#", ""):
        return not topic.startswith("$") or pattern == ""
    p, t = pattern.split("/"), topic.split("/")
    for i, part in enumerate(p):
        if part == "#":
            return True
        if i >= len(t):
            return False
        if part != "+" and part != t[i]:
            return False
    return len(p) == len(t)


def numbers_of(payload: bytes) -> dict[str, float]:
    """The numbers in a payload: a plain number gives the field "", a JSON object its numeric fields
    (nested ones joined with a dot). Booleans and texts are left out."""
    text = payload[:20000].strip()
    if not text:
        return {}
    try:
        value = json.loads(text)
    except (ValueError, UnicodeDecodeError):
        return {}
    found: dict[str, float] = {}

    def walk(v, prefix: str, depth: int) -> None:
        if len(found) >= MAX_FIELDS:
            return
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, (int, float)):
            if math.isfinite(v):
                found[prefix] = float(v)
        elif isinstance(v, dict) and depth < 3:
            for k, sub in v.items():
                walk(sub, f"{prefix}.{k}" if prefix else str(k), depth + 1)

    walk(value, "", 0)
    return found


def decode(payload: bytes | None, z: int) -> bytes:
    if payload is None:
        return b""
    return zlib.decompress(payload) if z else payload


@dataclass
class Exception_:
    pattern: str
    raw_days: int | None = None       # None = as everywhere, 0 = not at all
    series_days: int | None = None

    def public(self) -> dict:
        return asdict(self)


@dataclass
class Retention:
    raw_days: int = 14
    series_days: int = 365
    bucket: int = 300
    exceptions: list[dict] = field(default_factory=lambda: [
        {"pattern": "frigate/+/stats", "raw_days": 0, "series_days": 30, "changes_only": False},
        {"pattern": "zigbee2mqtt/bridge/logging", "raw_days": 3, "series_days": 0, "changes_only": False},
        {"pattern": "$SYS/#", "raw_days": 1, "series_days": 30, "changes_only": True},
        # Home Assistant's own mirror (mqtt_statestream): every change comes with all attributes again;
        # Home Assistant keeps the history itself
        {"pattern": "homeassistant/+/+/last_updated", "raw_days": 0, "series_days": 0, "changes_only": False},
        {"pattern": "homeassistant/+/+/last_changed", "raw_days": 0, "series_days": 0, "changes_only": False},
        {"pattern": "homeassistant/+/+/last_reported", "raw_days": 0, "series_days": 0, "changes_only": False},
        {"pattern": "homeassistant/+/+/+", "raw_days": 3, "series_days": 30, "changes_only": True},
    ])

    def rule(self, topic: str) -> tuple[int, int, bool]:
        """(raw days, series days, only changes) for a topic: the first exception that matches wins."""
        for e in self.exceptions:
            if topic_matches(e["pattern"], topic):
                raw = self.raw_days if e.get("raw_days") is None else e["raw_days"]
                series = self.series_days if e.get("series_days") is None else e["series_days"]
                return raw, series, bool(e.get("changes_only"))
        return self.raw_days, self.series_days, False


def clean_retention(raw: dict) -> Retention:
    r = Retention()
    if "raw_days" in raw:
        r.raw_days = _within(raw["raw_days"], 0, 3650, "raw_days")
    if "series_days" in raw:
        r.series_days = _within(raw["series_days"], 0, 3650, "series_days")
    if "bucket" in raw:
        if int(raw["bucket"]) not in BUCKETS:
            raise ValueError("bucket must be one of 60, 300, 900, 3600")
        r.bucket = int(raw["bucket"])
    if "exceptions" in raw:
        out = []
        for e in raw["exceptions"] or []:
            pattern = " ".join(str(e.get("pattern", "")).split())
            if not pattern:
                continue
            if len(pattern) > 300:
                raise ValueError("pattern too long")
            out.append({"pattern": pattern,
                        "raw_days": None if e.get("raw_days") in (None, "") else _within(e["raw_days"], 0, 3650, "raw_days"),
                        "series_days": None if e.get("series_days") in (None, "") else _within(e["series_days"], 0, 3650, "series_days"),
                        "changes_only": bool(e.get("changes_only"))})
        if len(out) > 100:
            raise ValueError("too many exceptions")
        r.exceptions = out
    return r


def _within(value, low: int, high: int, name: str) -> int:
    v = int(value)
    if not low <= v <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return v


@dataclass
class Message:
    broker: str
    topic: str
    payload: bytes
    qos: int
    retain: bool
    ts: float
    same: bool = False      # the same content as the message before on this topic


RAW_SCHEMA = """
CREATE TABLE IF NOT EXISTS msg (ts REAL NOT NULL, broker TEXT NOT NULL, topic TEXT NOT NULL,
  payload BLOB, z INTEGER NOT NULL DEFAULT 0, size INTEGER NOT NULL, qos INTEGER NOT NULL, retain INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS msg_topic ON msg (broker, topic, ts);
CREATE INDEX IF NOT EXISTS msg_ts ON msg (ts);
"""

SERIES_SCHEMA = """
CREATE TABLE IF NOT EXISTS num (broker TEXT NOT NULL, topic TEXT NOT NULL, field TEXT NOT NULL,
  bucket INTEGER NOT NULL, n INTEGER NOT NULL, sum REAL NOT NULL, min REAL NOT NULL, max REAL NOT NULL, last REAL NOT NULL,
  PRIMARY KEY (broker, topic, field, bucket)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS num_bucket ON num (bucket);
"""

STATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS topic (broker TEXT NOT NULL, topic TEXT NOT NULL, payload BLOB, prev BLOB,
  ts REAL, prev_ts REAL, first_ts REAL, count INTEGER NOT NULL DEFAULT 0, retain INTEGER, qos INTEGER,
  interval REAL, PRIMARY KEY (broker, topic)) WITHOUT ROWID;
"""


def _connect(path: Path, schema: str, readonly: bool = False) -> sqlite3.Connection:
    if readonly:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10, check_same_thread=False)
    else:
        con = sqlite3.connect(path, timeout=30, check_same_thread=False)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
        con.executescript(schema)
    return con


class Storage:
    """Writes in batches from its own thread; reads from any thread with their own connections."""

    def __init__(self, data: Path, retention):
        self.root = data
        self.raw_dir = data / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.retention = retention                  # callable → Retention
        self.series_path = data / "series.db"
        self.state_path = data / "state.db"
        _connect(self.series_path, SERIES_SCHEMA).close()
        _connect(self.state_path, STATE_SCHEMA).close()
        self._rules: Retention | None = None         # the last rules that could be read
        self.queue: queue.Queue = queue.Queue(maxsize=200_000)
        self.dropped = 0
        self.written = 0
        self._day: str | None = None
        self._raw: sqlite3.Connection | None = None
        self._series: sqlite3.Connection | None = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------ writing

    def put(self, msg: Message) -> None:
        try:
            self.queue.put_nowait(msg)
        except queue.Full:
            self.dropped += 1

    def _rules_to_write(self) -> Retention:
        """The rules for what comes in now. With damaged settings the last known ones, and without any
        every message word for word: too much can be thinned out later, too little does not come back."""
        try:
            self._rules = self.retention()
        except DamagedFile:
            return self._rules or Retention(exceptions=[])
        return self._rules

    def _raw_for(self, ts: float) -> sqlite3.Connection:
        day = datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
        if day != self._day or self._raw is None:
            if self._raw is not None:
                self._raw.close()
            self._raw = _connect(self.raw_dir / f"{day}.db", RAW_SCHEMA)
            self._day = day
        return self._raw

    def flush(self, limit: int = 20000) -> int:
        """Write what is waiting. Called by the writer thread (and by tests)."""
        batch: list[Message] = []
        while len(batch) < limit:
            try:
                batch.append(self.queue.get_nowait())
            except queue.Empty:
                break
        if not batch:
            return 0
        rules = self._rules_to_write()
        width = rules.bucket
        with self._lock:
            if self._series is None:
                self._series = _connect(self.series_path, SERIES_SCHEMA)
            by_day: dict[str, list[tuple]] = {}
            numbers: dict[tuple, list[float]] = {}
            for m in batch:
                raw_days, series_days, changes_only = rules.rule(m.topic)
                if raw_days > 0 and not (changes_only and m.same):
                    body = m.payload[:MAX_PAYLOAD]
                    z = 0
                    if len(body) >= COMPRESS_FROM:
                        packed = zlib.compress(body, 6)
                        if len(packed) < len(body):
                            body, z = packed, 1
                    day = datetime.fromtimestamp(m.ts).strftime("%Y-%m-%d")
                    by_day.setdefault(day, []).append(
                        (m.ts, m.broker, m.topic, body, z, len(m.payload), m.qos, int(m.retain)))
                if series_days > 0 and not m.retain:
                    for name, value in numbers_of(m.payload).items():
                        key = (m.broker, m.topic, name, int(m.ts // width) * width)
                        numbers.setdefault(key, []).append(value)
            for day, rows in by_day.items():
                con = self._raw_for(time.mktime(datetime.strptime(day, "%Y-%m-%d").timetuple()) + 1)
                con.executemany("INSERT INTO msg VALUES (?,?,?,?,?,?,?,?)", rows)
                con.commit()
            if numbers:
                self._series.executemany(
                    "INSERT INTO num VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(broker, topic, field, bucket) DO UPDATE SET "
                    "n = n + excluded.n, sum = sum + excluded.sum, min = MIN(min, excluded.min), "
                    "max = MAX(max, excluded.max), last = excluded.last",
                    [(*k, len(v), sum(v), min(v), max(v), v[-1]) for k, v in numbers.items()])
                self._series.commit()
        self.written += len(batch)
        return len(batch)

    def save_state(self, rows: list[tuple]) -> None:
        """(broker, topic, payload, prev, ts, prev_ts, first_ts, count, retain, qos, interval) per changed topic."""
        if not rows:
            return
        con = _connect(self.state_path, STATE_SCHEMA)
        try:
            con.executemany("INSERT OR REPLACE INTO topic VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
            con.commit()
        finally:
            con.close()

    def load_state(self) -> list[tuple]:
        con = _connect(self.state_path, STATE_SCHEMA)
        try:
            return con.execute("SELECT broker, topic, payload, prev, ts, prev_ts, first_ts, count, retain, qos, interval "
                               "FROM topic").fetchall()
        finally:
            con.close()

    def forget_state(self, broker: str, topic: str | None = None) -> None:
        con = _connect(self.state_path, STATE_SCHEMA)
        try:
            if topic is None:
                con.execute("DELETE FROM topic WHERE broker = ?", (broker,))
            else:
                con.execute("DELETE FROM topic WHERE broker = ? AND topic = ?", (broker, topic))
            con.commit()
        finally:
            con.close()

    def close(self) -> None:
        with self._lock:
            for con in (self._raw, self._series):
                if con is not None:
                    con.close()
            self._raw = self._series = None
            self._day = None

    # ------------------------------------------------------------ forgetting

    def purge(self, today: date | None = None) -> dict:
        """Delete what is older than allowed. Whole day files first, then the exceptions inside the
        files that stay, then the averages. Nothing goes while the settings are damaged (DamagedFile)."""
        rules = self.retention()
        today = today or date.today()
        keep_raw = max([rules.raw_days] + [e["raw_days"] for e in rules.exceptions if e.get("raw_days")])
        removed_files = 0
        for path in sorted(self.raw_dir.glob("*.db")):
            try:
                day = date.fromisoformat(path.stem)
            except ValueError:
                continue
            if (today - day).days >= keep_raw:
                with self._lock:
                    if self._day == path.stem and self._raw is not None:
                        self._raw.close()
                        self._raw, self._day = None, None
                for suffix in ("", "-wal", "-shm"):
                    try:
                        os.remove(str(path) + suffix)
                    except FileNotFoundError:
                        pass
                removed_files += 1
                continue
            # inside a file that stays: topics whose own rule is shorter (also the default against a longer exception)
            age = (today - day).days
            shorter = [e for e in rules.exceptions if e.get("raw_days") is not None and e["raw_days"] <= age]
            default_gone = rules.raw_days <= age
            if not shorter and not default_gone:
                continue
            with self._lock:
                con = _connect(path, RAW_SCHEMA)
                try:
                    topics = [r[0] for r in con.execute("SELECT DISTINCT topic FROM msg")]
                    drop = [t for t in topics if rules.rule(t)[0] <= age]
                    if drop:
                        con.executemany("DELETE FROM msg WHERE topic = ?", [(t,) for t in drop])
                        con.commit()
                finally:
                    con.close()
        rows = 0
        with self._lock:
            if self._series is None:
                self._series = _connect(self.series_path, SERIES_SCHEMA)
            now = time.time()
            shortest = min([rules.series_days] + [e["series_days"] for e in rules.exceptions
                                                  if e.get("series_days") is not None])
            candidates = self._series.execute("SELECT DISTINCT topic FROM num WHERE bucket < ?",
                                              (now - shortest * 86400,)).fetchall()
            for (topic,) in candidates:
                cut = now - rules.rule(topic)[1] * 86400
                rows += self._series.execute("DELETE FROM num WHERE topic = ? AND bucket < ?", (topic, cut)).rowcount
            self._series.commit()
        return {"files": removed_files, "series_rows": rows}

    # ------------------------------------------------------------ reading

    def days(self) -> list[str]:
        return sorted(p.stem for p in self.raw_dir.glob("*.db") if len(p.stem) == 10)

    def _files_between(self, since: float, until: float) -> list[Path]:
        first = datetime.fromtimestamp(since).date()
        last = datetime.fromtimestamp(until).date()
        out = []
        d = first
        while d <= last:
            p = self.raw_dir / f"{d.isoformat()}.db"
            if p.exists():
                out.append(p)
            d += timedelta(days=1)
        return out

    def history(self, broker: str, topic: str, since: float = 0, until: float | None = None, limit: int = 200) -> list[dict]:
        """Messages of one topic, newest first."""
        until = until or time.time() + 60
        since = since or until - 86400 * 400
        files = list(reversed(self._files_between(max(since, until - 86400 * 400), until)))
        out: list[dict] = []
        for path in files:
            con = _connect(path, RAW_SCHEMA, readonly=True)
            try:
                for row in con.execute("SELECT ts, payload, z, size, qos, retain FROM msg WHERE broker = ? AND topic = ? "
                                       "AND ts >= ? AND ts <= ? ORDER BY ts DESC LIMIT ?",
                                       (broker, topic, since, until, limit - len(out))):
                    out.append({"ts": row[0], "payload": decode(row[1], row[2]), "size": row[3], "qos": row[4],
                                "retain": bool(row[5])})
            except sqlite3.DatabaseError as exc:
                log.warning("reading %s: %s", path.name, exc)
            finally:
                con.close()
            if len(out) >= limit:
                break
        return out

    def stream(self, since: float, until: float, *, broker: str = "", pattern: str = "", contains: str = "",
               limit: int = 500, newest_first: bool = True) -> list[dict]:
        """All messages in a time range, optionally filtered by broker, topic pattern and text."""
        files = self._files_between(since, until)
        if newest_first:
            files.reverse()
        order = "DESC" if newest_first else "ASC"
        out: list[dict] = []
        needle = contains.lower().encode()
        sql = "SELECT ts, broker, topic, payload, z, size, qos, retain FROM msg WHERE ts >= ? AND ts <= ?"
        args: list = [since, until]
        if broker:
            sql += " AND broker = ?"
            args.append(broker)
        prefix = pattern.split("+")[0].split("#")[0] if pattern else ""
        if prefix:
            sql += " AND topic >= ? AND topic < ?"
            args += [prefix, prefix + "\U0010ffff"]
        sql += f" ORDER BY ts {order}"
        for path in files:
            con = _connect(path, RAW_SCHEMA, readonly=True)
            try:
                for row in con.execute(sql, args):
                    topic = row[2]
                    if pattern and not topic_matches(pattern, topic):
                        continue
                    body = decode(row[3], row[4])
                    if needle and needle not in body.lower() and needle.decode() not in topic.lower():
                        continue
                    out.append({"ts": row[0], "broker": row[1], "topic": topic, "payload": body, "size": row[5],
                                "qos": row[6], "retain": bool(row[7])})
                    if len(out) >= limit:
                        break
            except sqlite3.DatabaseError as exc:
                log.warning("reading %s: %s", path.name, exc)
            finally:
                con.close()
            if len(out) >= limit:
                break
        return out

    def series(self, broker: str, topic: str, field_: str, since: float, until: float, width: int = 0) -> list[dict]:
        """Averages of one numeric field; ``width`` merges buckets further (0 = as stored)."""
        con = _connect(self.series_path, SERIES_SCHEMA, readonly=True)
        try:
            rows = con.execute("SELECT bucket, n, sum, min, max, last FROM num WHERE broker = ? AND topic = ? AND field = ? "
                               "AND bucket >= ? AND bucket <= ? ORDER BY bucket", (broker, topic, field_, since, until)).fetchall()
        finally:
            con.close()
        if width and rows:
            merged: dict[int, list] = {}
            for b, n, s, lo, hi, last in rows:
                key = int(b // width) * width
                m = merged.setdefault(key, [0, 0.0, lo, hi, last])
                m[0] += n; m[1] += s; m[2] = min(m[2], lo); m[3] = max(m[3], hi); m[4] = last
            rows = [(k, *v) for k, v in sorted(merged.items())]
        return [{"ts": b, "avg": s / n if n else None, "min": lo, "max": hi, "last": last, "n": n}
                for b, n, s, lo, hi, last in rows]

    def fields(self, broker: str, topic: str) -> list[str]:
        con = _connect(self.series_path, SERIES_SCHEMA, readonly=True)
        try:
            return [r[0] for r in con.execute("SELECT DISTINCT field FROM num WHERE broker = ? AND topic = ? ORDER BY field",
                                              (broker, topic))]
        finally:
            con.close()

    def sizes(self) -> dict:
        def size(paths) -> int:
            total = 0
            for p in paths:
                for suffix in ("", "-wal"):
                    try:
                        total += os.path.getsize(str(p) + suffix)
                    except OSError:
                        pass
            return total
        raw = list(self.raw_dir.glob("*.db"))
        return {"raw": size(raw), "series": size([self.series_path]), "state": size([self.state_path]),
                "days": len(raw), "oldest": min((p.stem for p in raw), default=None)}

    def busiest(self, hours: int = 24, limit: int = 15) -> list[dict]:
        """The chattiest topics of the last hours – to suggest exceptions."""
        until = time.time()
        since = until - hours * 3600
        counts: dict[str, list[int]] = {}
        for path in self._files_between(since, until):
            con = _connect(path, RAW_SCHEMA, readonly=True)
            try:
                for topic, n, b in con.execute("SELECT topic, COUNT(*), SUM(size) FROM msg WHERE ts >= ? GROUP BY topic", (since,)):
                    c = counts.setdefault(topic, [0, 0])
                    c[0] += n; c[1] += b or 0
            finally:
                con.close()
        total = sum(c[0] for c in counts.values()) or 1
        top = sorted(counts.items(), key=lambda kv: -kv[1][1])[:limit]
        return [{"topic": t, "messages": c[0], "bytes": c[1], "share": round(100 * c[0] / total, 1)} for t, c in top]


class Writer(threading.Thread):
    """Empties the queue once a second and forgets old things once a night."""

    def __init__(self, storage: Storage, stop: threading.Event):
        super().__init__(daemon=True, name="funk-writer")
        self.storage = storage
        self.stop = stop
        self.last_purge = 0.0

    def run(self) -> None:
        while not self.stop.is_set():
            try:
                while self.storage.flush():
                    pass
                if time.time() - self.last_purge > 6 * 3600:
                    self.last_purge = time.time()
                    log.info("forgotten: %s", self.storage.purge())
            except DamagedFile as exc:
                log.error("nothing is thinned out: %s is damaged (%s)", exc.path, exc.why)
            except Exception:
                log.exception("writing failed")
            self.stop.wait(1.0)
        try:
            self.storage.flush(limit=10**9)
        finally:
            self.storage.close()
