"""Open pages learn about changes: the counter, the stream and who reports what.
MQTT traffic is not among it – the pages poll for that."""

import asyncio
import json

from fastapi.testclient import TestClient

from funk.changes import Changes, topics_for

from conftest import login
from test_core import add_broker, feed


def _collect(changes: Changes, last_id: str | None, rounds: int) -> list[str]:
    """Run the stream for a few rounds, as a page would see it."""
    async def run():
        out, left = [], [rounds]

        async def gone():
            left[0] -= 1
            return left[0] <= 0
        async for chunk in changes.stream(last_id, gone):
            out.append(chunk)
        return out
    return asyncio.run(run())


def _events(chunks: list[str]) -> list[tuple[str, dict]]:
    found = []
    for chunk in chunks:
        lines = dict(line.split(": ", 1) for line in chunk.strip().split("\n") if ": " in line and not line.startswith(":"))
        if "event" in lines:
            found.append((lines["event"], json.loads(lines["data"])))
    return found


def _mcp(api: TestClient, name: str, **arguments) -> dict:
    res = api.post("/api/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                     "params": {"name": name, "arguments": arguments}})
    assert res.status_code == 200, res.text
    return res.json()["result"]


def test_topics_for_paths():
    assert topics_for("/api/favorites") == ("favorites",)
    assert topics_for("/api/forget") == ("topics",)
    assert topics_for("/api/retained/clear") == ("topics",)
    assert topics_for("/api/brokers/haus") == ("settings", "topics")
    for path in ("/api/watch", "/api/watch/ignore", "/api/templates", "/api/retention", "/api/system/settings",
                 "/api/ai", "/api/users/paul", "/api/security", "/api/security/api-keys/k1"):
        assert topics_for(path) == ("settings",), path
    for quiet in ("/api/login", "/api/logout", "/api/setup", "/api/me/prefs", "/api/mcp", "/api/publish",
                  "/api/ask", "/api/explain", "/api/ai/test", "/api/security/test", "/api/retention/purge"):
        assert topics_for(quiet) == (), quiet


def test_since_and_gaps():
    changes = Changes()
    assert changes.since(0) == []
    changes.notify("topics", origin="tab1")
    changes.notify("")                                   # nothing to say: no event
    assert changes.seq == 1
    assert [(s, set(t), o) for s, t, o in changes.since(0)] == [(1, {"topics"}, "tab1")]
    for _ in range(300):
        changes.notify("settings")
    assert changes.since(0) is None                      # too far behind: reload everything


def test_stream_hello_change_resync():
    changes = Changes()
    assert _events(_collect(changes, None, 1)) == [("hello", {})]
    changes.notify("favorites", origin="a")
    changes.notify("settings", origin="b")
    got = _events(_collect(changes, f"{changes.boot}-0", 1))
    assert ("change", {"topics": ["favorites"], "origin": "a"}) in got
    assert ("change", {"topics": ["settings"], "origin": "b"}) in got
    # an id from before a restart: the page reloads all
    assert _events(_collect(changes, "123-4", 1))[0][0] == "resync"


def test_stream_ends_on_shutdown():
    changes = Changes()
    changes.closing.set()
    assert _events(_collect(changes, None, 100)) == [("hello", {})]


def test_writes_are_reported(app, client: TestClient):
    changes = app.state.changes
    seq = changes.seq
    login(client)
    assert changes.seq == seq                            # signing in is no change
    add_broker(client)
    feed(app, "zigbee2mqtt/Werkstatt", {"temperature": 11})
    assert changes.seq > seq                             # a new broker is a setting
    seq = changes.seq
    client.get("/api/topics")
    assert changes.seq == seq                            # reading is none
    feed(app, "zigbee2mqtt/Werkstatt", {"temperature": 12})
    assert changes.seq == seq                            # MQTT traffic neither: the pages poll for it
    res = client.put("/api/favorites", json={"keys": ["haus|zigbee2mqtt/Werkstatt"]},
                     headers={"X-Client-Id": "tab-7"})
    assert res.status_code == 200, res.text
    [(_, topics, origin)] = changes.since(seq)
    assert set(topics) == {"favorites"} and origin == "tab-7"
    seq = changes.seq
    assert client.post("/api/forget", json={"broker": "haus", "topic": "zigbee2mqtt/Werkstatt"}).status_code == 200
    assert [set(t) for _, t, _ in changes.since(seq)] == [{"topics"}]
    seq = changes.seq
    assert client.post("/api/forget", json={"broker": "nirgends", "topic": "x"}).status_code == 404
    assert changes.seq == seq                            # a refused write changed nothing
    assert client.post("/api/publish", json={"broker": "haus", "topic": "a", "payload": "1"}).status_code == 409
    assert changes.seq == seq                            # sending is never reported (and here not connected)


def test_mcp_writes_are_reported(app, api: TestClient, monkeypatch):
    add_broker(api)
    feed(app, "zigbee2mqtt/Werkstatt", {"temperature": 11})
    feed(app, "haus/licht", "an", retain=True)
    api.put("/api/system/settings", json={"mcp": True})
    sent = []
    monkeypatch.setattr(app.state.connections, "publish", lambda *a: sent.append(a))
    changes = app.state.changes
    seq = changes.seq
    assert not _mcp(api, "find_topics", search="werk")["isError"]
    assert changes.seq == seq                            # reading tools stay quiet
    assert not _mcp(api, "publish", topic="haus/licht/set", payload="aus")["isError"]
    assert changes.seq == seq                            # sending comes back through the polling
    assert not _mcp(api, "clear_retained", topic="haus/licht")["isError"]
    assert [set(t) for _, t, _ in changes.since(seq)] == [{"topics"}]
    assert len(sent) == 2


def test_events_need_a_login(client: TestClient):
    assert client.get("/api/events").status_code == 401
