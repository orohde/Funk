"""Devices instead of topics: which topics belong to one thing, and how that thing is doing.

Recognised by what the topics say about themselves:

* **Zigbee2MQTT** – ``<base>/bridge/devices`` lists every device with name, model and power source;
  ``<base>/<name>`` is its state, ``<base>/<name>/availability`` says online or offline.
* **Frigate** – ``frigate/stats`` names the cameras with their frame rate; events come under
  ``frigate/<camera>/<object>``.
* **Everything else** – the first two levels of a topic make one device ("xsense/keller").

The watchman then looks at every device: offline, battery low, or silent for much longer than usual.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from .hub import Hub, TopicState

SKIP_ROOTS = {"$SYS", "homeassistant"}       # discovery and broker figures are no devices


def _json(payload: bytes):
    try:
        return json.loads(payload)
    except (ValueError, UnicodeDecodeError):
        return None


@dataclass
class WatchConfig:
    enabled: bool = True
    battery: int = 20               # warn below this many percent
    silence_factor: float = 4.0     # silent = quiet for this many times the usual interval …
    silence_min: int = 30           # … and at least this many minutes
    regular_max: int = 6 * 3600     # only devices that usually speak at least this often (seconds) can be "silent"
    notify: bool = False            # send findings to ntfy (address under Settings → Security)
    ignored: list[str] = field(default_factory=list)   # device keys "broker|id" that are never a finding


@dataclass
class Device:
    key: str                        # "broker|source|id"
    broker: str
    source: str                     # zigbee, frigate, other
    id: str
    name: str
    model: str = ""
    vendor: str = ""
    power: str = ""                 # Battery, Mains …
    topics: list[str] = field(default_factory=list)
    state_topic: str = ""
    ts: float = 0.0
    interval: float | None = None
    values: dict = field(default_factory=dict)
    online: bool | None = None
    problems: list[dict] = field(default_factory=list)

    def public(self) -> dict:
        return {"key": self.key, "broker": self.broker, "source": self.source, "id": self.id, "name": self.name,
                "model": self.model, "vendor": self.vendor, "power": self.power, "topics": self.topics,
                "state_topic": self.state_topic, "ts": self.ts, "interval": self.interval, "values": self.values,
                "online": self.online, "problems": self.problems}


SHOWN = ("state", "brightness", "temperature", "humidity", "battery", "linkquality", "occupancy", "contact",
         "illuminance", "illuminance_lux", "power", "energy", "action", "water_leak", "smoke", "co2", "pressure",
         "position", "color_temp", "voltage", "current", "alarm", "fps", "camera_fps", "detection_fps")


TASMOTA_ROOTS = ("tele", "stat", "cmnd")


def _short(payload: bytes):
    text = payload[:60].decode("utf-8", "replace").strip()
    try:
        number = float(text)
        return int(number) if number.is_integer() and abs(number) < 1e12 else number
    except ValueError:
        return text


def _values(payload: bytes) -> dict:
    data = _json(payload)
    if not isinstance(data, dict):
        text = payload[:60].decode("utf-8", "replace")
        return {"value": text} if text else {}
    out = {k: data[k] for k in SHOWN if k in data and not isinstance(data[k], (dict, list))}
    return out


def build(hub: Hub, brokers: list[str] | None = None) -> list[Device]:
    topics = hub.snapshot()
    by_broker: dict[str, dict[str, TopicState]] = {}
    for st in topics:
        if brokers is None or st.broker in brokers:
            by_broker.setdefault(st.broker, {})[st.topic] = st
    devices: list[Device] = []
    for broker, items in by_broker.items():
        used: set[str] = set()
        # ---- Zigbee2MQTT
        for topic, st in items.items():
            if not topic.endswith("/bridge/devices"):
                continue
            base = topic[: -len("/bridge/devices")]
            listing = _json(st.payload)
            if not isinstance(listing, list):
                continue
            for d in listing:
                if not isinstance(d, dict) or d.get("type") == "Coordinator":
                    continue
                name = d.get("friendly_name") or d.get("ieee_address") or "?"
                state_topic = f"{base}/{name}"
                own = [t for t in items if t == state_topic or t.startswith(state_topic + "/")]
                used.update(own)
                definition = d.get("definition") or {}
                dev = Device(key=f"{broker}|zigbee|{d.get('ieee_address') or name}", broker=broker, source="zigbee",
                             id=d.get("ieee_address") or name, name=name, model=definition.get("model") or d.get("model_id") or "",
                             vendor=definition.get("vendor") or d.get("manufacturer") or "", power=d.get("power_source") or "",
                             topics=sorted(own), state_topic=state_topic)
                state = items.get(state_topic)
                if state:
                    dev.ts, dev.interval, dev.values = state.ts, state.interval, _values(state.payload)
                for t in own:
                    dev.ts = max(dev.ts, items[t].ts)
                avail = items.get(state_topic + "/availability")
                if avail:
                    a = _json(avail.payload)
                    word = (a.get("state") if isinstance(a, dict) else avail.payload.decode("utf-8", "replace")).strip().lower()
                    dev.online = word == "online"
                devices.append(dev)
            used.update(t for t in items if t.startswith(base + "/bridge"))
        # ---- Frigate
        stats = next((st for t, st in items.items() if t.endswith("frigate/stats")), None)
        if stats:
            root = stats.topic[: -len("/stats")]
            data = _json(stats.payload) or {}
            cameras = data.get("cameras") if isinstance(data, dict) else None
            for cam, info in (cameras or {}).items():
                own = sorted(t for t in items if t.startswith(f"{root}/{cam}/"))
                used.update(own)
                dev = Device(key=f"{broker}|frigate|{cam}", broker=broker, source="frigate", id=cam, name=cam,
                             model="camera", vendor="Frigate", power="Mains", topics=own, state_topic=f"{root}/{cam}")
                if isinstance(info, dict):
                    dev.values = {k: info[k] for k in ("camera_fps", "detection_fps") if k in info}
                dev.ts = max([items[t].ts for t in own] + [stats.ts])
                dev.online = (info or {}).get("camera_fps", 1) > 0 if isinstance(info, dict) else None
                last = max((items[t] for t in own if t.count and not t.endswith("/state")), key=lambda s: s.ts, default=None)
                if last is not None:
                    dev.values["last"] = last.topic.rsplit("/", 1)[-1]
                devices.append(dev)
            used.update(t for t in items if t.startswith(root + "/"))
        # ---- Tasmota: tele/<name>/…, stat/<name>/…, cmnd/<name>/…
        tasmota: dict[str, list[str]] = {}
        for topic in items:
            parts = topic.split("/")
            if topic not in used and len(parts) >= 3 and parts[0] in TASMOTA_ROOTS:
                tasmota.setdefault(parts[1], []).append(topic)
        for name, own in tasmota.items():
            if not any(t.startswith("tele/") for t in own):
                continue
            used.update(own)
            newest = max((items[t] for t in own), key=lambda s: s.ts)
            sensor = items.get(f"tele/{name}/SENSOR") or items.get(f"tele/{name}/STATE") or newest
            dev = Device(key=f"{broker}|tasmota|{name}", broker=broker, source="other", id=name, name=name,
                         model="Tasmota", topics=sorted(own), state_topic=sensor.topic, ts=newest.ts,
                         interval=sensor.interval, values=_values(sensor.payload))
            lwt = items.get(f"tele/{name}/LWT")
            if lwt is not None:
                dev.online = lwt.payload.strip().lower() == b"online"
            devices.append(dev)
        # ---- the rest: by the first two levels; a root with several plain values is one device
        groups: dict[str, list[str]] = {}
        for topic in items:
            if topic in used:
                continue
            parts = topic.split("/")
            if parts[0] in SKIP_ROOTS or parts[0].startswith("$"):
                continue
            groups.setdefault("/".join(parts[:2]), []).append(topic)
        leaves: dict[str, list[str]] = {}
        for gid, own in groups.items():
            if "/" in gid and own == [gid]:
                leaves.setdefault(gid.split("/", 1)[0], []).append(gid)
        for root, gids in leaves.items():
            if len(gids) >= 3:
                groups[root] = groups.get(root, []) + [t for g in gids for t in groups.pop(g)]
        for gid, own in groups.items():
            newest = max((items[t] for t in own), key=lambda s: s.ts)
            regular = [items[t].interval for t in own if items[t].interval]
            plain = [t for t in own if t.count("/") == gid.count("/") + 1 and len(items[t].payload) <= 60]
            if len(plain) >= 3:
                values = {t.rsplit("/", 1)[-1]: _short(items[t].payload) for t in sorted(plain)}
            else:
                values = _values(newest.payload)
            dev = Device(key=f"{broker}|other|{gid}", broker=broker, source="other", id=gid, name=gid,
                         topics=sorted(own), state_topic=newest.topic if len(own) > 1 or own[0] != gid else gid, ts=newest.ts,
                         interval=min(regular) if regular else None, values=values)
            status = next((items[t] for t in own if t.rsplit("/", 1)[-1] in ("status", "connection", "availability", "LWT")), None)
            if status is not None:
                word = status.payload.strip().lower()
                if word in (b"online", b"connected", b"offline", b"disconnected", b"lost"):
                    dev.online = word in (b"online", b"connected")
            devices.append(dev)
    return devices


def judge(devices: list[Device], config: WatchConfig, now: float | None = None) -> list[Device]:
    """Fill in the problems of every device and return the list (problems first)."""
    now = now or time.time()
    for d in devices:
        d.problems = []
        if d.key in config.ignored:
            continue
        if d.online is False:
            d.problems.append({"kind": "offline", "text": "offline"})
        battery = d.values.get("battery")
        if isinstance(battery, (int, float)) and not isinstance(battery, bool) and battery < config.battery:
            d.problems.append({"kind": "battery", "text": f"Akku {battery:g} %", "value": battery})
        if d.interval and d.ts and d.interval <= config.regular_max and d.online is not False:
            quiet = now - d.ts
            if quiet > max(config.silence_factor * d.interval, config.silence_min * 60):
                d.problems.append({"kind": "silent", "text": f"still seit {_span(quiet)}", "quiet": round(quiet),
                                   "usual": round(d.interval)})
    return sorted(devices, key=lambda d: (not d.problems, d.source, d.name.lower()))


def _span(seconds: float) -> str:
    if seconds < 3600:
        return f"{int(seconds // 60)} min"
    if seconds < 86400 * 2:
        return f"{seconds / 3600:.0f} h"
    return f"{seconds / 86400:.0f} Tagen"
