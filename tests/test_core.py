"""Storage, hub, devices and the API around them – without a broker: messages go straight into the hub."""
import json
import time
from datetime import date, timedelta

import pytest

from funk.devices import WatchConfig, build, judge
from funk.storage import Retention, numbers_of, topic_matches


def feed(app, topic, payload, ts=None, retain=False, broker="haus"):
    if isinstance(payload, (dict, list)):
        payload = json.dumps(payload)
    app.state.hub.ingest(broker, topic, payload.encode() if isinstance(payload, str) else payload, 0, retain, ts)


def add_broker(api, name="haus"):
    res = api.post("/api/brokers", json={"name": name, "host": "127.0.0.1", "enabled": False})
    assert res.status_code == 201, res.text


def test_patterns_and_numbers():
    assert topic_matches("zigbee2mqtt/+/availability", "zigbee2mqtt/Lampe/availability")
    assert not topic_matches("zigbee2mqtt/+/availability", "zigbee2mqtt/a/b/availability")
    assert topic_matches("frigate/#", "frigate/einfahrt/car")
    assert topic_matches("frigate/#", "frigate")
    assert not topic_matches("#", "$SYS/broker/uptime")
    assert numbers_of(b'{"battery": 87, "state": "ON", "update": {"installed_version": 5}, "ok": true}') == \
        {"battery": 87.0, "update.installed_version": 5.0}
    assert numbers_of(b"21.5") == {"": 21.5}
    assert numbers_of(b"online") == {}
    r = Retention(exceptions=[{"pattern": "frigate/+/stats", "raw_days": 0, "series_days": 30}])
    assert r.rule("frigate/garten/stats") == (0, 30, False)
    assert r.rule("zigbee2mqtt/x") == (14, 365, False)
    d = Retention()
    assert d.rule("homeassistant/sensor/aussen/state") == (3, 30, True)
    assert d.rule("homeassistant/sensor/aussen/last_updated")[:2] == (0, 0)
    assert d.rule("homeassistant/sensor/aussen/config") == (3, 30, True)


def test_ingest_store_and_read(app, api):
    add_broker(api)
    now = time.time()
    for i in range(5):
        feed(app, "zigbee2mqtt/Werkstatt", {"temperature": 10 + i, "battery": 50}, ts=now - 600 + i * 120)
    feed(app, "frigate/garten/stats", {"fps": 5}, ts=now)          # not kept word for word
    app.state.storage.flush()
    hist = api.get("/api/history", params={"broker": "haus", "topic": "zigbee2mqtt/Werkstatt"}).json()
    assert len(hist) == 5 and json.loads(hist[0]["payload"])["temperature"] == 14
    assert api.get("/api/history", params={"broker": "haus", "topic": "frigate/garten/stats"}).json() == []
    t = api.get("/api/topic", params={"broker": "haus", "topic": "zigbee2mqtt/Werkstatt"}).json()
    assert t["count"] == 5 and json.loads(t["prev"])["temperature"] == 13 and "temperature" in t["fields"]
    assert 100 < t["interval"] < 140
    series = api.get("/api/series", params={"broker": "haus", "topic": "zigbee2mqtt/Werkstatt", "field": "temperature"}).json()
    assert series and min(s["min"] for s in series) == 10
    changed = api.get("/api/topics").json()
    seq = changed["seq"]
    assert {t["topic"] for t in changed["topics"]} == {"zigbee2mqtt/Werkstatt", "frigate/garten/stats"}
    feed(app, "zigbee2mqtt/Werkstatt", {"temperature": 20})
    again = api.get("/api/topics", params={"after": seq}).json()
    assert [t["topic"] for t in again["topics"]] == ["zigbee2mqtt/Werkstatt"]
    live = api.get("/api/live", params={"after": seq}).json()
    assert len(live["messages"]) == 1
    app.state.storage.flush()
    found = api.get("/api/stream", params={"since": now - 3600, "pattern": "zigbee2mqtt/#", "contains": "20"}).json()
    assert found and found[0]["topic"] == "zigbee2mqtt/Werkstatt"


def test_repeated_retained_is_no_news(app, api):
    add_broker(api)
    feed(app, "zigbee2mqtt/Lampe", "ON", retain=True)
    feed(app, "zigbee2mqtt/Lampe", "ON", retain=True)      # reconnect: the broker repeats it
    assert app.state.hub.get("haus", "zigbee2mqtt/Lampe").count == 1


def test_state_survives_a_restart(settings, app, api):
    add_broker(api)
    feed(app, "xsense/keller", {"battery": 18})
    app.state.hub.save()
    from funk.app import create_app
    again = create_app(settings, background=False)
    assert again.state.hub.get("haus", "xsense/keller").count == 1


def test_purge_removes_old_days(app, api):
    add_broker(api)
    storage = app.state.storage
    old = time.time() - 20 * 86400
    feed(app, "zigbee2mqtt/alt", "1", ts=old)
    feed(app, "zigbee2mqtt/neu", "1")
    storage.flush()
    assert len(storage.days()) == 2
    storage.purge()
    assert len(storage.days()) == 1


def test_purge_inside_a_day_by_exception(app, api):
    add_broker(api)
    api.put("/api/retention", json={"exceptions": [{"pattern": "zigbee2mqtt/bridge/logging", "raw_days": 1}]})
    storage = app.state.storage
    two_days = time.time() - 2 * 86400
    feed(app, "zigbee2mqtt/bridge/logging", "x", ts=two_days)
    feed(app, "zigbee2mqtt/Lampe", "ON", ts=two_days)
    storage.flush()
    storage.purge()
    left = storage.stream(two_days - 10, two_days + 10)
    assert [r["topic"] for r in left] == ["zigbee2mqtt/Lampe"]


def test_devices_from_zigbee2mqtt(app, api):
    add_broker(api)
    now = time.time()
    feed(app, "zigbee2mqtt/bridge/devices", [
        {"type": "Coordinator", "ieee_address": "0x0"},
        {"friendly_name": "Werkstatt", "ieee_address": "0x1", "power_source": "Battery",
         "definition": {"model": "SNZB-02", "vendor": "SONOFF"}},
        {"friendly_name": "Deckenlicht Flur", "ieee_address": "0x2", "power_source": "Mains (single phase)",
         "definition": {"model": "LED2201G8", "vendor": "IKEA"}}], retain=True)
    for i in range(6):
        feed(app, "zigbee2mqtt/Werkstatt", {"temperature": 11, "battery": 12}, ts=now - 8 * 3600 - (6 - i) * 600)
    feed(app, "zigbee2mqtt/Deckenlicht Flur", {"state": "OFF"}, retain=True)
    feed(app, "zigbee2mqtt/Deckenlicht Flur/availability", {"state": "offline"}, retain=True)
    feed(app, "xsense/keller/rauch", {"battery": 80})
    devices = {d.name: d for d in judge(build(app.state.hub), WatchConfig())}
    assert set(devices) == {"Werkstatt", "Deckenlicht Flur", "xsense/keller"}
    kinds = {p["kind"] for p in devices["Werkstatt"].problems}
    assert kinds == {"battery", "silent"}
    assert [p["kind"] for p in devices["Deckenlicht Flur"].problems] == ["offline"]
    assert devices["xsense/keller"].problems == []
    listed = api.get("/api/devices").json()
    assert listed[0]["problems"]


def test_rights_per_broker(client, api):
    add_broker(api, "haus")
    add_broker(api, "test")
    api.post("/api/users", json={"name": "paul", "password": "x" * 12, "areas": {"haus": "read"}})
    client.headers.pop("Authorization")
    from conftest import login
    login(client, "paul", "x" * 12)
    assert client.get("/api/me").json()["areas"] == ["haus"]
    assert client.get("/api/topic", params={"broker": "test", "topic": "a"}).status_code == 404
    res = client.post("/api/publish", json={"broker": "haus", "topic": "a", "payload": "1"})
    assert res.status_code == 403



def test_the_colour_of_the_look_follows_the_account(client):
    from conftest import login
    login(client)
    assert client.get("/api/me").json()["accent"] == ""
    assert client.put("/api/me/prefs", json={"accent": "lagune"}).json()["accent"] == "lagune"
    assert client.get("/api/me").json()["accent"] == "lagune"
    assert client.put("/api/me/prefs", json={"accent": "pink"}).status_code == 400       # only the colours of palette.css
    assert client.get("/api/me").json()["accent"] == "lagune"
    assert client.put("/api/me/prefs", json={"accent": ""}).json()["accent"] == ""

def test_mcp(app, api):
    add_broker(api)
    feed(app, "zigbee2mqtt/Werkstatt", {"temperature": 11})
    assert api.post("/api/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 403
    api.put("/api/system/settings", json={"mcp": True})
    tools = api.post("/api/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()["result"]["tools"]
    assert {"find_topics", "get_topic", "publish", "list_devices"} <= {t["name"] for t in tools}
    res = api.post("/api/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                     "params": {"name": "find_topics", "arguments": {"search": "werk"}}}).json()
    assert "Werkstatt" in res["result"]["content"][0]["text"]
    app.state.storage.flush()
    res = api.post("/api/mcp", json={"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                     "params": {"name": "messages_around", "arguments": {"at": time.time(), "seconds": 60}}}).json()
    assert "Werkstatt" in res["result"]["content"][0]["text"]


def test_moment_from_question():
    from funk.assistant import guess_moment
    from datetime import datetime
    noon = datetime(2026, 12, 10, 12, 0).timestamp()
    assert datetime.fromtimestamp(guess_moment("was war um 03:25?", noon)).strftime("%d %H:%M") == "10 03:25"
    assert datetime.fromtimestamp(guess_moment("um 18:10 Uhr", noon)).strftime("%d %H:%M") == "09 18:10"
    assert guess_moment("warum ist das Licht aus?", noon) is None


def test_only_changes_are_kept_where_wanted(app, api):
    add_broker(api)
    now = time.time()
    for i in range(3):
        feed(app, "homeassistant/sensor/aussen/friendly_name", "Außen", ts=now - 10 + i)
        feed(app, "zigbee2mqtt/Taster", {"action": "single"}, ts=now - 10 + i)
    app.state.storage.flush()
    rows = app.state.storage.stream(now - 60, now)
    topics = [r["topic"] for r in rows]
    assert topics.count("homeassistant/sensor/aussen/friendly_name") == 1
    assert topics.count("zigbee2mqtt/Taster") == 3          # a button pressed three times is three presses


def test_stored_copy_never_overwrites_what_was_heard(settings, app, api):
    add_broker(api)
    hub = app.state.hub
    feed(app, "zigbee2mqtt/Lampe", "ON")                    # live
    feed(app, "zigbee2mqtt/Lampe", "OFF", retain=True)       # an older stored copy on re-subscribing
    assert hub.get("haus", "zigbee2mqtt/Lampe").payload == b"ON"
    hub.save()
    from funk.app import create_app
    again = create_app(settings, background=False)
    again.state.hub.ingest("haus", "zigbee2mqtt/Lampe", b"DIM", 0, True)   # changed while Funk! was off
    assert again.state.hub.get("haus", "zigbee2mqtt/Lampe").payload == b"DIM"


def test_branches_split_big_trees():
    from funk.brokers import branches
    topics = [f"homeassistant/sensor/e{i}/state" for i in range(900)] + ["zigbee2mqtt/a", "zigbee2mqtt/bridge/devices", "solo"]
    got = dict(branches(topics, 400))
    assert got["zigbee2mqtt/#"] == 2 and got["solo/#"] == 1
    assert sum(got.values()) == len(topics)
    assert all(n <= 400 for n in got.values())


def test_ask_gives_the_ai_the_moment(app, api, monkeypatch):
    from funk.ai import Completion
    add_broker(api)
    now = time.time()
    feed(app, "zigbee2mqtt/Deckenlicht Küche", {"state": "OFF"}, ts=now - 30)
    app.state.storage.flush()
    seen = {}

    def fake(system, prompt, max_tokens=2000, **kw):
        seen["prompt"] = prompt
        return Completion("Das Licht `zigbee2mqtt/Deckenlicht Küche` war aus.", "test", 1, 1, 0.0, 0.1)

    monkeypatch.setattr(app.state.ai, "complete", fake)
    res = api.post("/api/ask", json={"question": "Was war los?", "at": now - 30, "seconds": 60})
    assert res.status_code == 200, res.text
    assert res.json()["topics"] == ["zigbee2mqtt/Deckenlicht Küche"]
    assert "Deckenlicht Küche" in seen["prompt"] and "OFF" in seen["prompt"]


def test_empty_message_takes_topic_out_of_the_tree(app, api):
    add_broker(api)
    feed(app, "nuki/alt/state", "1", retain=True)
    assert app.state.hub.get("haus", "nuki/alt/state")
    app.state.hub.ingest("haus", "nuki/alt/state", b"", 0, False, time.time())
    assert app.state.hub.get("haus", "nuki/alt/state") is None
    app.state.storage.flush()
    assert api.get("/api/history", params={"broker": "haus", "topic": "nuki/alt/state"}).status_code == 200


def test_states_that_could_not_be_saved_are_due_again(app, api, monkeypatch):
    add_broker(api)
    hub = app.state.hub
    feed(app, "zigbee2mqtt/Lampe", "ON")
    with monkeypatch.context() as m:
        def full(rows):
            raise OSError("disk full")
        m.setattr(app.state.storage, "save_state", full)
        with pytest.raises(OSError):
            hub.save()
    assert hub.save() == 1 and hub.save() == 0


def test_live_says_what_it_left_out(app, api):
    add_broker(api)
    feed(app, "a", "0")
    seq = api.get("/api/live").json()["seq"]
    for i in range(5):
        feed(app, "a", str(i + 1))
    some = api.get("/api/live", params={"after": seq, "limit": 2}).json()
    assert [m["payload"] for m in some["messages"]] == ["4", "5"] and some["skipped"] == 3
    assert api.get("/api/live", params={"after": seq}).json()["skipped"] == 0
    assert api.get("/api/live", params={"limit": 2}).json()["skipped"] == 0          # the first look is no gap
