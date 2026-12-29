"""What is going on right now: the last message of every topic, how often it speaks, and a short
ring of the newest messages for the live view.

Everything arrives through ``ingest`` from the MQTT threads. Readers ask with a sequence number
("everything after 4711") and get only what changed – the browser polls once a second and stays
small even with a busy broker.
"""

from __future__ import annotations

import collections
import threading
import time
from dataclasses import dataclass

from .storage import Message, Storage

RING = 5000                 # newest messages kept in memory for the live view
PREVIEW = 160               # characters of a payload shown in lists
MAX_KEEP = 1024 * 1024      # bytes of the last and previous payload kept per topic (Zigbee2MQTT's device list is large)


def text_of(payload: bytes, limit: int | None = None) -> str:
    body = payload if limit is None else payload[: limit * 4]
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return f"<{len(payload)} bytes binary>"
    if limit is not None and len(text) > limit:
        return text[:limit] + "…"
    return text


@dataclass
class TopicState:
    broker: str
    topic: str
    payload: bytes = b""
    prev: bytes | None = None
    ts: float = 0.0
    prev_ts: float = 0.0
    first_ts: float = 0.0
    count: int = 0
    retain: bool = False
    qos: int = 0
    interval: float | None = None     # smoothed seconds between messages
    seq: int = 0
    dirty: bool = False
    fresh: bool = False               # heard since this start (restored states are not)

    def public(self, full: bool = False) -> dict:
        out = {"broker": self.broker, "topic": self.topic, "ts": self.ts, "count": self.count,
               "retain": self.retain, "qos": self.qos, "interval": self.interval, "size": len(self.payload),
               "value": text_of(self.payload, PREVIEW)}
        if full:
            out["payload"] = text_of(self.payload)
            out["prev"] = text_of(self.prev) if self.prev is not None else None
            out["prev_ts"] = self.prev_ts
            out["first_ts"] = self.first_ts
        return out


class Hub:
    def __init__(self, storage: Storage):
        self.storage = storage
        self.lock = threading.Lock()
        self.topics: dict[tuple[str, str], TopicState] = {}
        self.ring: collections.deque = collections.deque(maxlen=RING)
        self.seq = 0
        self.rate: collections.deque = collections.deque(maxlen=3600)   # messages per second, last hour
        self._second = int(time.time())
        self._count = 0
        self.connected: dict[str, dict] = {}                            # broker -> {ok, error, since}
        self.listeners: list = []                                       # callables(msg) – the watchman
        self._restore()

    def _restore(self) -> None:
        gone = []
        for (broker, topic, payload, prev, ts, prev_ts, first_ts, count, retain, qos, interval) in self.storage.load_state():
            if not payload:         # deleted at the broker before the restart
                gone.append((broker, topic))
                continue
            self.topics[(broker, topic)] = TopicState(broker, topic, payload or b"", prev, ts or 0, prev_ts or 0,
                                                      first_ts or 0, count or 0, bool(retain), qos or 0, interval)
        for broker, topic in gone:
            self.storage.forget_state(broker, topic)

    # ------------------------------------------------------------ in

    def ingest(self, broker: str, topic: str, payload: bytes, qos: int, retain: bool, ts: float | None = None) -> None:
        ts = ts or time.time()
        with self.lock:
            key = (broker, topic)
            st = self.topics.get(key)
            if st is None:
                st = self.topics[key] = TopicState(broker, topic, first_ts=ts)
            if retain and st.count and (st.fresh or st.payload == payload[:MAX_KEEP]):
                # The broker's stored copy, sent again on every (re)subscription. Live messages never carry
                # the retain flag, so what we heard since the start is newer or the same: nothing happened.
                if st.payload == payload[:MAX_KEEP]:
                    st.retain = True
                st.fresh = True
                return
            self.seq += 1
            st.fresh = True
            same = bool(st.count) and st.payload == payload[:MAX_KEEP]
            if st.count and not retain and st.ts:
                gap = ts - st.ts
                if gap > 0:
                    st.interval = gap if st.interval is None else 0.8 * st.interval + 0.2 * gap
            if st.count:
                st.prev, st.prev_ts = st.payload, st.ts
            st.payload = payload[:MAX_KEEP]
            st.ts, st.qos, st.retain = ts, qos, retain
            st.count += 1
            st.seq = self.seq
            st.dirty = True
            self.ring.append((self.seq, ts, broker, topic, payload[:4096], qos, retain))
            second = int(ts)
            if second != self._second:
                for _ in range(min(3600, max(0, second - self._second - 1))):
                    self.rate.append(0)
                self.rate.append(self._count)
                self._second, self._count = second, 0
            self._count += 1
        self.storage.put(Message(broker, topic, payload, qos, retain, ts, same))
        if not payload:
            # An empty message deletes a retained one at the broker: the topic leaves the tree
            # (its history stays in the log); if it speaks again, it comes back.
            self.forget(broker, topic)
        for fn in self.listeners:
            try:
                fn(broker, topic, payload, ts)
            except Exception:       # noqa: BLE001 – a listener must not stop the flow
                pass

    def connection(self, broker: str, ok: bool, error: str = "") -> None:
        with self.lock:
            self.connected[broker] = {"ok": ok, "error": error, "since": time.time()}

    # ------------------------------------------------------------ out

    def changed(self, after: int, brokers: list[str] | None = None) -> dict:
        """Topics changed after a sequence number (0 = all), and the number to ask with next time."""
        with self.lock:
            items = [st.public() for st in self.topics.values() if not after or st.seq > after]
            seq = self.seq
        if brokers is not None:
            items = [i for i in items if i["broker"] in brokers]
        return {"seq": seq, "topics": items}

    def get(self, broker: str, topic: str) -> TopicState | None:
        with self.lock:
            return self.topics.get((broker, topic))

    def live(self, after: int, brokers: list[str] | None = None, limit: int = 500) -> dict:
        """The newest messages after a sequence number; ``skipped``: how many more there were since then."""
        with self.lock:
            rows = [r for r in self.ring if r[0] > after]
            seq = self.seq
            skipped = max(0, self.ring[0][0] - after - 1) if after and self.ring else 0     # fell out of the ring
        if brokers is not None:
            rows = [r for r in rows if r[2] in brokers]
        if after:
            skipped += max(0, len(rows) - limit)
        rows = rows[-limit:]
        return {"seq": seq, "skipped": skipped, "messages": [{"seq": s, "ts": ts, "broker": b, "topic": t, "payload": text_of(p, 2000),
                                          "size": len(p), "qos": q, "retain": r} for s, ts, b, t, p, q, r in rows]}

    def per_second(self) -> float:
        with self.lock:
            recent = list(self.rate)[-60:]
        return round(sum(recent) / len(recent), 1) if recent else 0.0

    def per_minute(self, minutes: int = 60) -> list[int]:
        with self.lock:
            secs = list(self.rate)[-minutes * 60:]
        return [sum(secs[i:i + 60]) for i in range(0, len(secs), 60)]

    def forget(self, broker: str, topic: str | None = None) -> int:
        with self.lock:
            keys = [k for k in self.topics if k[0] == broker and (topic is None or k[1] == topic)]
            for k in keys:
                del self.topics[k]
        self.storage.forget_state(broker, topic)
        return len(keys)

    def save(self) -> int:
        """Write changed topic states (every few seconds and at the end)."""
        with self.lock:
            rows, saved = [], []
            for st in self.topics.values():
                if st.dirty:
                    st.dirty = False
                    saved.append(st)
                    rows.append((st.broker, st.topic, st.payload, st.prev, st.ts, st.prev_ts, st.first_ts, st.count,
                                 int(st.retain), st.qos, st.interval))
        try:
            self.storage.save_state(rows)
        except Exception:
            with self.lock:                 # not stored (disk full, database busy): they are due again next time
                for st in saved:
                    st.dirty = True
            raise
        return len(rows)

    def snapshot(self) -> list[TopicState]:
        with self.lock:
            return list(self.topics.values())
