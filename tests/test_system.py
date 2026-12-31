"""The files in the data folder: damaged ones are said and kept, one process at a time; the shared menu."""

import dataclasses
import os
import subprocess
import sys
import time
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from fundament.files import DamagedFile

from funk.app import create_app

from conftest import login
from test_core import add_broker, feed

TEMPLATE = {"name": "Licht an", "broker": "haus", "topic": "haus/licht/set", "payload": "on", "qos": 0, "retain": False}


def test_damaged_settings_are_said_and_kept(api: TestClient, settings):
    """A damaged file is no fresh installation: what was set must not be replaced by the defaults."""
    add_broker(api)
    for name, change in (("system", {"mcp": True}), ("ai", {"monthly_limit_usd": 3}), ("templates", [TEMPLATE]),
                         ("brokers", {"label": "Haus"})):
        address = {"system": "/api/system/settings", "brokers": "/api/brokers/haus"}.get(name, f"/api/{name}")
        change = {"name": "haus", **change} if name == "brokers" else change
        assert api.put(address, json=change).status_code == 200, name
        path = settings.data / f"{name}.json"
        assert path.stat().st_mode & 0o777 == 0o600
        good = path.read_text()
        path.write_text(good[:-4])
        for got in (api.get("/api/brokers" if name == "brokers" else address), api.put(address, json=change)):
            assert got.status_code == 503 and got.json()["detail"] == {"code": "damaged file", "file": f"{name}.json"}
        assert path.read_text() == good[:-4]
        path.write_text(good)
        assert api.put(address, json=change).status_code == 200


@pytest.mark.parametrize("text", ['{"retention": []}', '{"retention": {"raw_days": "viel"}}', '{"mcp": "false"}',
                                  '{"watch": {"battery": "20"}}', "[]", ""])
def test_wrong_values_are_damage_too(api: TestClient, settings, text):
    (settings.data / "system.json").write_text(text)
    assert api.get("/api/system/settings").status_code == 503


def test_damaged_retention_loses_no_message(app, api: TestClient, settings):
    """Neither the message that waits nor the old ones: the defaults may keep less than somebody decided."""
    add_broker(api)
    assert api.put("/api/retention", json={"raw_days": 100, "exceptions": []}).status_code == 200
    storage = app.state.storage
    feed(app, "haus/a", "1")
    storage.flush()
    old = settings.data / "raw" / f"{date.today() - timedelta(days=50)}.db"
    old.write_bytes(b"")
    (settings.data / "system.json").write_text('{"retention": {"raw')
    feed(app, "zigbee2mqtt/bridge/logging", "2")
    feed(app, "frigate/kamera/stats", "3")                       # the defaults would not keep it at all
    assert storage.flush() == 2
    assert [m["payload"] for m in storage.history("haus", "frigate/kamera/stats")] == [b"3"]
    with pytest.raises(DamagedFile):
        storage.purge()
    assert old.exists() and api.post("/api/retention/purge").status_code == 503
    # the same after a restart, when no rules are known yet
    storage.close()
    again = create_app(settings, background=False)
    feed(again, "frigate/kamera/stats", "4")
    assert again.state.storage.flush() == 1
    assert len(again.state.storage.history("haus", "frigate/kamera/stats")) == 2


def test_starts_with_a_damaged_list_of_brokers(settings):
    """The app says what is wrong instead of staying away, and FUNK_MQTT_URL does not replace the list."""
    path = settings.data / "brokers.json"
    path.write_text('{"version": 1, "brokers": [{"name": "haus", "pass')
    with TestClient(create_app(dataclasses.replace(settings, mqtt_url="mqtt://127.0.0.1:1"))) as client:
        login(client)
        assert client.get("/api/status").status_code == 503
        assert client.get("/api/security").status_code == 200
    assert path.read_text().endswith("pass")


def test_limits_of_the_settings(api: TestClient):
    good = {"battery": 100, "silence_factor": 1.5, "silence_min": 10080, "regular_max": 60, "notify": True, "enabled": False}
    saved = api.put("/api/watch", json=good).json()
    assert {k: saved[k] for k in good} == good
    for bad in ({"battery": 0}, {"battery": 101}, {"silence_factor": 1.4}, {"silence_min": 0}, {"regular_max": 604801}):
        assert api.put("/api/watch", json={"enabled": True, **bad}).status_code == 400, bad
    assert api.get("/api/watch").json()["enabled"] is False          # all or nothing
    for bad in ({"raw_days": -1}, {"series_days": 3651}, {"bucket": 61}):
        assert api.put("/api/retention", json=bad).status_code == 400, bad
    assert api.put("/api/retention", json={"raw_days": 0, "bucket": 60}).json()["raw_days"] == 0
    assert api.get("/api/system/settings").json()["watch"]["battery"] == 100


def test_pins_stay_beside_the_shared_preferences(client: TestClient, settings):
    login(client)
    assert client.put("/api/favorites", json={"keys": ["haus|b", "haus|a"]}).json() == ["haus|b", "haus|a"]
    assert client.put("/api/me/prefs", json={"language": "fr", "accent": "lagune"}).status_code == 200
    assert client.put("/api/me/prefs", json={"accent": "pink"}).status_code == 400       # only the colours of palette.css
    assert client.put("/api/favorites", json={"keys": ["haus|a", "haus|b"]}).json() == ["haus|a", "haus|b"]
    me = client.get("/api/me").json()
    assert (me["language"], me["accent"]) == ("fr", "lagune")
    assert client.put("/api/favorites", json={"keys": ["haus|b"]}).json() == ["haus|b"]


def test_a_second_process_does_not_touch_the_data(tmp_path):
    """Turned away before anything is opened: not one file appears."""
    data = tmp_path / "data"
    data.mkdir()
    code = ("import fundament.files as f, sys; f.only_one_process(__import__('pathlib').Path(sys.argv[1]), wait=0); "
            "print('da', flush=True); sys.stdin.read()")
    first = subprocess.Popen([sys.executable, "-c", code, data], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert first.stdout.readline() == "da\n"
        second = subprocess.Popen([sys.executable, "-m", "funk"], stderr=subprocess.DEVNULL,
                                  env={**os.environ, "FUNK_DATA": str(data), "FUNK_PORT": "0"})
        time.sleep(4)                    # it waits up to 20 seconds for a predecessor to leave
        assert second.poll() is None and [p.name for p in data.iterdir()] == [".lock"]
        second.kill()
        second.wait()
    finally:
        first.kill()
        first.wait()


def test_the_shared_menu_is_served(client: TestClient):
    page = client.get("/").text
    assert "data-settings-menu" in page and page.index("fundament/menu.js") < page.index('src="app.js"')
    for name in ("menu.js", "menu.css"):
        assert client.get(f"/fundament/{name}").status_code == 200
