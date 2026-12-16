"""The MQTT brokers Funk! listens to, and one connection per broker.

Kept in ``brokers.json`` (mode 600, the passwords are in it). A broker is what other apps of the
family call an area: accounts get read or write rights per broker; "write" means "may send".
"""

from __future__ import annotations

import json
import logging
import os
import re
import ssl
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import paho.mqtt.client as mqtt

log = logging.getLogger("funk.mqtt")

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
COLORS = ("#0070f2", "#e76500", "#30914c", "#a100c2", "#c0399f", "#0f828f", "#7a5c00", "#5b738b")


class BrokerError(ValueError):
    pass


@dataclass
class Broker:
    name: str                         # short key, also used in topics of the API: "haus"
    label: str = ""                   # shown in the app: "Haus (Mosquitto)"
    host: str = ""
    port: int = 1883
    username: str = ""
    password: str = ""
    tls: bool = False
    tls_insecure: bool = False        # accept a self-signed certificate
    client_id: str = ""
    subscribe: list[str] = field(default_factory=lambda: ["#"])
    system_topics: bool = True        # also listen to $SYS/#
    enabled: bool = True
    color: str = ""

    def public(self) -> dict:
        data = asdict(self)
        data.pop("password")
        data["password_set"] = bool(self.password)
        data["label"] = self.label or self.name
        return data


class BrokerStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def all(self) -> list[Broker]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return []
        known = Broker.__dataclass_fields__
        return [Broker(**{k: v for k, v in b.items() if k in known}) for b in raw.get("brokers", [])]

    def get(self, name: str) -> Broker | None:
        return next((b for b in self.all() if b.name == name), None)

    def _save(self, brokers: list[Broker]) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"version": 1, "brokers": [asdict(b) for b in brokers]}, indent=1,
                                  ensure_ascii=False), encoding="utf-8")
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.path)

    def put(self, data: dict, *, new: bool) -> Broker:
        with self._lock:
            brokers = self.all()
            name = str(data.get("name", "")).strip().lower()
            if not NAME_RE.match(name):
                raise BrokerError("invalid broker name")
            old = next((b for b in brokers if b.name == name), None)
            if new and old:
                raise BrokerError("broker already exists")
            if not new and not old:
                raise BrokerError("unknown broker")
            b = old or Broker(name=name, color=COLORS[len(brokers) % len(COLORS)])
            for key in ("label", "host", "username", "client_id", "color"):
                if key in data and data[key] is not None:
                    setattr(b, key, " ".join(str(data[key]).split())[:200])
            if data.get("password"):
                b.password = str(data["password"])[:500]
            if data.get("clear_password"):
                b.password = ""
            for key in ("tls", "tls_insecure", "system_topics", "enabled"):
                if key in data and data[key] is not None:
                    setattr(b, key, bool(data[key]))
            if data.get("port") is not None:
                port = int(data["port"])
                if not 1 <= port <= 65535:
                    raise BrokerError("port must be between 1 and 65535")
                b.port = port
            if data.get("subscribe") is not None:
                subs = [s.strip() for s in data["subscribe"] if str(s).strip()][:50]
                b.subscribe = subs or ["#"]
            if not b.host:
                raise BrokerError("host missing")
            brokers = [x for x in brokers if x.name != name] + [b]
            if old:     # keep the order
                brokers = [b if x.name == name else x for x in self.all()]
            self._save(brokers)
            return b

    def delete(self, name: str) -> None:
        with self._lock:
            brokers = self.all()
            if not any(b.name == name for b in brokers):
                raise BrokerError("unknown broker")
            self._save([b for b in brokers if b.name != name])

    def take_over(self, url: str) -> Broker | None:
        """First start: a broker from FUNK_MQTT_URL (mqtt://user:pass@host:port), only if none is set up."""
        if not url or self.all():
            return None
        from urllib.parse import unquote, urlsplit
        parts = urlsplit(url)
        if parts.scheme not in ("mqtt", "mqtts") or not parts.hostname:
            log.warning("FUNK_MQTT_URL is not an mqtt:// address, ignored")
            return None
        return self.put({"name": "haus", "label": "Haus", "host": parts.hostname,
                         "port": parts.port or (8883 if parts.scheme == "mqtts" else 1883),
                         "username": unquote(parts.username or ""), "password": unquote(parts.password or ""),
                         "tls": parts.scheme == "mqtts"}, new=True)


REFETCH_WAIT = 4          # seconds after connecting before the retained messages are fetched again
REFETCH_PORTION = 400     # topics per portion
REFETCH_PAUSE = 0.6       # seconds for one portion to arrive


def branches(topics: list[str], portion: int) -> list[tuple[str, int]]:
    """Topic filters ("a/b/#") that cover the given topics, each with at most ``portion`` known topics
    (as far as splitting allows), with the number of topics below them."""
    out: list[tuple[str, int]] = []

    def split(prefix: list[str], items: list[list[str]]) -> None:
        if len(items) <= portion or len(prefix) >= 6:
            out.append(("/".join(prefix + ["#"]), len(items)))
            return
        groups: dict[str, list[list[str]]] = {}
        exact = 0
        for parts in items:
            if len(parts) > len(prefix):
                groups.setdefault(parts[len(prefix)], []).append(parts)
            else:
                exact += 1
        if exact:
            out.append(("/".join(prefix), exact))
        for name in sorted(groups):
            split(prefix + [name], groups[name])

    split([], [t.split("/") for t in topics])
    return out


class Connection:
    """One broker: connects, listens to everything it may, reconnects by itself."""

    def __init__(self, broker: Broker, hub):
        self.broker = broker
        self.hub = hub
        self.client: mqtt.Client | None = None
        self.started = 0.0
        self.refetching = False
        self._recent: dict[str, tuple[bytes, float]] = {}

    def start(self) -> None:
        b = self.broker
        client_id = b.client_id or f"funk-{b.name}-{os.getpid()}"
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=True)
        if b.username:
            c.username_pw_set(b.username, b.password or None)
        if b.tls:
            ctx = ssl.create_default_context()
            if b.tls_insecure:
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
            c.tls_set_context(ctx)
        c.reconnect_delay_set(min_delay=2, max_delay=60)
        c.max_queued_messages_set(1000)
        c.on_connect = self._on_connect
        c.on_disconnect = self._on_disconnect
        c.on_message = self._on_message
        self.client = c
        self.started = time.time()
        self.hub.connection(b.name, False, "verbindet …")
        c.connect_async(b.host, b.port, keepalive=30)
        c.loop_start()

    def stop(self) -> None:
        if self.client is not None:
            try:
                self.client.disconnect()
                self.client.loop_stop()
            except Exception:       # noqa: BLE001
                pass
            self.client = None

    def _on_connect(self, client, userdata, flags, reason, properties=None):
        if reason.is_failure:
            text = {"Not authorized": "nicht berechtigt (Benutzer/Passwort?)",
                    "Bad user name or password": "Benutzer oder Passwort falsch"}.get(str(reason), str(reason))
            self.hub.connection(self.broker.name, False, text)
            log.warning("%s: connection refused: %s", self.broker.name, reason)
            return
        subs = [(s, 0) for s in self.broker.subscribe]
        if self.broker.system_topics:
            subs.append(("$SYS/#", 0))
        client.subscribe(subs)
        self.hub.connection(self.broker.name, True)
        log.info("%s: connected to %s:%s", self.broker.name, self.broker.host, self.broker.port)
        threading.Thread(target=self._fetch_missed, args=(client,), daemon=True, name=f"funk-refetch-{self.broker.name}").start()

    # Right after subscribing, the broker pours out every retained message at once. Mosquitto drops what
    # does not fit into its queue for the client ("Outgoing messages are being dropped"), so with thousands
    # of retained topics some never arrive. Subscribing again makes the broker send the retained messages
    # of a filter once more: Funk! does that branch by branch, in portions small enough to arrive whole.
    def _fetch_missed(self, client) -> None:
        time.sleep(REFETCH_WAIT)
        if self.client is not client or not client.is_connected():
            return
        own = set(self.broker.subscribe)
        if "#" not in own:
            return                                   # only for "everything"; narrower filters are cheap
        self.refetching = True
        portions = 0
        try:
            for _ in range(3):                       # a pass can reveal branches the first flood lost entirely
                known = self._known()
                batches, batch, size = [], [], 0
                for f, n in branches(known, REFETCH_PORTION):
                    if f in own:
                        continue
                    if batch and size + n > REFETCH_PORTION:
                        batches.append(batch)
                        batch, size = [], 0
                    batch.append(f)
                    size += n
                if batch:
                    batches.append(batch)
                for batch in batches:
                    if self.client is not client or not client.is_connected():
                        return
                    client.subscribe([(f, 0) for f in batch])
                    time.sleep(REFETCH_PAUSE)
                    client.unsubscribe(batch)
                    time.sleep(0.1)
                    portions += 1
                if len(self._known()) - len(known) < max(5, len(known) // 200):
                    break
        finally:
            time.sleep(1)
            self.refetching = False
            self._recent.clear()
        log.info("%s: retained messages fetched again in %d portions, %d topics known",
                 self.broker.name, portions, len(self._known()))

    def _known(self) -> list[str]:
        return [s.topic for s in self.hub.snapshot() if s.broker == self.broker.name and not s.topic.startswith("$")]

    def _on_disconnect(self, client, userdata, flags, reason, properties=None):
        before = self.hub.connected.get(self.broker.name, {})
        if before and not before.get("ok") and before.get("error"):
            return          # a refused connection ends like this too: keep the reason ("not authorised")
        self.hub.connection(self.broker.name, False, "getrennt" if not reason.is_failure else str(reason))

    def _on_message(self, client, userdata, msg):
        payload = bytes(msg.payload)
        if self.refetching and not msg.retain:
            # while a branch is subscribed twice, a live message may come twice
            now = time.monotonic()
            last = self._recent.get(msg.topic)
            self._recent[msg.topic] = (payload, now)
            if last and last[0] == payload and now - last[1] < 0.5:
                return
        self.hub.ingest(self.broker.name, msg.topic, payload, msg.qos, bool(msg.retain))

    def publish(self, topic: str, payload: bytes, qos: int = 0, retain: bool = False) -> None:
        if self.client is None or not self.client.is_connected():
            raise BrokerError("not connected")
        info = self.client.publish(topic, payload, qos=qos, retain=retain)
        info.wait_for_publish(timeout=5)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise BrokerError(f"publish failed ({mqtt.error_string(info.rc)})")


class Connections:
    def __init__(self, store: BrokerStore, hub):
        self.store = store
        self.hub = hub
        self.active: dict[str, Connection] = {}
        self._lock = threading.Lock()

    def sync(self) -> None:
        """Start, restart or stop connections so they match the settings."""
        with self._lock:
            wanted = {b.name: b for b in self.store.all() if b.enabled}
            for name in list(self.active):
                if name not in wanted or self.active[name].broker != wanted[name]:
                    self.active.pop(name).stop()
                    if name not in wanted:
                        self.hub.connection(name, False, "ausgeschaltet")
            for name, b in wanted.items():
                if name not in self.active:
                    conn = Connection(b, self.hub)
                    self.active[name] = conn
                    try:
                        conn.start()
                    except Exception as exc:     # noqa: BLE001 – a bad host must not stop the others
                        self.hub.connection(name, False, str(exc)[:200])
                        log.warning("%s: %s", name, exc)

    def stop(self) -> None:
        with self._lock:
            for conn in self.active.values():
                conn.stop()
            self.active.clear()

    def publish(self, broker: str, topic: str, payload: bytes, qos: int = 0, retain: bool = False) -> None:
        conn = self.active.get(broker)
        if conn is None:
            raise BrokerError("not connected")
        conn.publish(topic, payload, qos, retain)
