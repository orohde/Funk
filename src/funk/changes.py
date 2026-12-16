"""Tell open pages that something changed on the server (Server-Sent Events).

Every write by a person – from a page, the API or an MCP tool – calls ``Changes.notify`` with
one or more topics; ``GET /api/events`` streams them to every open page, which then reloads what
it shows with its own rights. An event names only the topic, never a broker or a message:
nothing leaks between users.

Topics:
  "favorites"  a list of pinned topics changed (/api/favorites)
  "topics"     topics left the tree (/api/forget, /api/retained/clear, a removed broker)
  "settings"   brokers, watch, templates, retention, system, AI, users, security

Unlike the sister apps, MQTT traffic itself never makes an event: the brokers say far too much
(many messages a second), and the pages already fetch new topics and messages by sequence number
(``/api/topics?after=``, ``/api/live?after=``). Polling only ever adds, though: what leaves
the tree, and what a person changes in the settings, it does not see – only that goes here.
Sending (/api/publish, MCP ``publish``) reports nothing for the same reason: what was sent comes
back from the broker through the polling. The background (watchman, broker threads) stays quiet.

One process, so a counter in memory is enough. Writers run in threads (sync routes), the stream
runs on the event loop: the stream looks at the counter twice a second instead of being woken,
which needs nothing but a lock.
"""

from __future__ import annotations

import asyncio
import json
import threading
import time
from collections import deque
from typing import AsyncIterator, Callable

POLL_SECONDS = 0.5
PING_SECONDS = 20          # a comment now and then: proxies cut idle connections
KEEP = 200                 # events kept for a page that reconnects (Last-Event-ID)
RETRY_MS = 3000

# first matching path prefix wins; None = no event (reading, signing in, own account, tests, sending, AI)
ROUTE_TOPICS: tuple[tuple[str, tuple[str, ...] | None], ...] = (
    ("/api/mcp", None),                 # the tools report themselves (reading ones and publish not at all)
    ("/api/login", None), ("/api/logout", None), ("/api/setup", None),
    ("/api/me/", None),
    ("/api/ai/test", None), ("/api/security/test", None),
    ("/api/publish", None),             # comes back from the broker through the polling
    ("/api/ask", None), ("/api/explain", None),   # AI answers, nothing stored
    ("/api/retention/purge", None),     # thins out the stored history; tree and settings stay as they are
    ("/api/favorites", ("favorites",)),
    ("/api/forget", ("topics",)), ("/api/retained/clear", ("topics",)),
    ("/api/brokers", ("settings", "topics")),   # a removed broker may take its topics along
    ("/api/", ("settings",)),
)


def topics_for(path: str) -> tuple[str, ...]:
    for prefix, topics in ROUTE_TOPICS:
        if path == prefix.rstrip("/") or path.startswith(prefix):
            return topics or ()
    return ()


class Changes:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._seq = 0
        self._log: deque[tuple[int, frozenset[str], str]] = deque(maxlen=KEEP)
        self.closing = threading.Event()        # set on shutdown: streams end, uvicorn may stop
        self.boot = f"{int(time.time())}"       # a reconnect after a restart cannot match old ids

    @property
    def seq(self) -> int:
        return self._seq

    def notify(self, *topics: str, origin: str = "") -> int:
        topics = frozenset(t for t in topics if t)
        if not topics:
            return self._seq
        with self._lock:
            self._seq += 1
            self._log.append((self._seq, topics, (origin or "")[:64]))
            return self._seq

    def since(self, seq: int) -> list[tuple[int, frozenset[str], str]] | None:
        """Events after ``seq``; None when some of them are no longer kept (the page reloads all)."""
        with self._lock:
            if seq >= self._seq:
                return []
            if not self._log or self._log[0][0] > seq + 1:
                return None
            return [e for e in self._log if e[0] > seq]

    def parse_last_id(self, value: str | None) -> int | None:
        """``<boot>-<seq>`` from the page; None when it is missing or from before a restart."""
        if not value:
            return None
        boot, _, seq = value.partition("-")
        if boot != self.boot or not seq.isdigit():
            return -1
        return int(seq)

    async def stream(self, last_id: str | None, gone: Callable[[], "asyncio.Future[bool]"]) -> AsyncIterator[str]:
        parsed = self.parse_last_id(last_id)
        yield f"retry: {RETRY_MS}\n\n"
        if parsed is None:                       # fresh page: start from now
            seq = self._seq
            yield f"id: {self.boot}-{seq}\nevent: hello\ndata: {{}}\n\n"
        elif parsed < 0 or self.since(parsed) is None:
            seq = self._seq                      # restart or too long away: reload everything
            yield f"id: {self.boot}-{seq}\nevent: resync\ndata: {{}}\n\n"
        else:
            seq = parsed
        quiet = 0.0
        while not self.closing.is_set():
            events = self.since(seq)
            if events is None:
                seq = self._seq
                yield f"id: {self.boot}-{seq}\nevent: resync\ndata: {{}}\n\n"
                quiet = 0.0
            elif events:
                seq = events[-1][0]
                # one message per origin: a page skips what it caused itself
                by_origin: dict[str, set[str]] = {}
                for _, topics, origin in events:
                    by_origin.setdefault(origin, set()).update(topics)
                for origin, topics in by_origin.items():
                    data = json.dumps({"topics": sorted(topics), "origin": origin})
                    yield f"id: {self.boot}-{seq}\nevent: change\ndata: {data}\n\n"
                quiet = 0.0
            elif quiet >= PING_SECONDS:
                yield ": ping\n\n"
                quiet = 0.0
            if await gone():
                return
            await asyncio.sleep(POLL_SECONDS)
            quiet += POLL_SECONDS
