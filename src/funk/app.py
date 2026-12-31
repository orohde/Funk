"""The web application: API and UI."""

from __future__ import annotations

import json
import logging
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from fundament.ai import AIError, AIService, add_ai
from fundament.changes import QUIET, add_changes
from fundament.files import DamagedFile, judging, lock_for, only_one_process, read_json, write_json
from fundament.look import add_look
from fundament.oidc import OidcSettings
from fundament.prefs import add_prefs
from fundament.routes import NewUser as NewAccount, add_routes, prepare
from fundament.shield import add_limits, add_shield
from fundament.updates import UpdateCheck, add_updates

from . import __version__, notices
from .assistant import Assistant
from .auth import User, auth, current_user, require_admin
from .brokers import BrokerError, BrokerStore, Connections
from .config import Settings, load_settings
from .devices import build, judge
from .hub import Hub, text_of
from .prefs import PrefsStore
from .storage import Storage, Writer
from .system import SystemStore

log = logging.getLogger("funk")
STATIC = Path(__file__).parent / "static"
MAX_TEMPLATES = 200
UPDATE_SERVICE = "https://version.worldgate.de"

# What a write changes for the open pages, first match wins (see fundament.changes):
#   "favorites"  a list of pinned topics
#   "topics"     topics left the tree (/api/forget, /api/retained/clear, a removed broker)
#   "settings"   brokers, watch, templates, retention, system, AI, users, security
# Unlike the sister apps, MQTT traffic itself never makes an event: the brokers say far too much (many
# messages a second), and the pages already fetch new topics and messages by sequence number
# (``/api/topics?after=``, ``/api/live?after=``). Polling only ever adds, though: what leaves the tree, and
# what a person changes in the settings, it does not see – only that goes here.
ROUTE_TOPICS = (
    ("/api/mcp", None),                 # the tools report themselves (reading ones and publish not at all)
    *QUIET,
    ("/api/publish", None),             # comes back from the broker through the polling
    ("/api/ask", None), ("/api/explain", None),   # AI answers, nothing stored
    ("/api/retention/purge", None),     # thins out the stored history; tree and settings stay as they are
    ("/api/favorites", ("favorites",)),
    ("/api/forget", ("topics",)), ("/api/retained/clear", ("topics",)),
    ("/api/brokers", ("settings", "topics")),   # a removed broker may take its topics along
    ("/api/", ("settings",)),
)


class NewUser(NewAccount):
    areas: dict[str, str] = Field(default_factory=dict, description="broker -> read|write (write = may send)")


class BrokerIn(BaseModel):
    name: str = Field(max_length=32, description="short key: lower-case letters, digits, - and _")
    label: str | None = Field(None, max_length=80)
    host: str | None = Field(None, max_length=200)
    port: int | None = None
    username: str | None = Field(None, max_length=200)
    password: str | None = Field(None, max_length=500)
    clear_password: bool = False
    tls: bool | None = None
    tls_insecure: bool | None = None
    client_id: str | None = Field(None, max_length=100)
    subscribe: list[str] | None = Field(None, max_length=50)
    system_topics: bool | None = None
    enabled: bool | None = None
    color: str | None = Field(None, max_length=20)


class PublishIn(BaseModel):
    broker: str = Field(max_length=32)
    topic: str = Field(min_length=1, max_length=1000)
    payload: str = Field("", max_length=256 * 1024)
    qos: int = Field(0, ge=0, le=2)
    retain: bool = False


class ClearIn(BaseModel):
    broker: str = Field(max_length=32)
    topic: str = Field(min_length=1, max_length=1000, description="a topic, or a branch when ``below`` is true")
    below: bool = Field(False, description="also every retained topic below it")


class ForgetIn(BaseModel):
    broker: str = Field(max_length=32)
    topic: str = Field(min_length=1, max_length=1000)
    below: bool = False


class Template(BaseModel):
    name: str = Field(max_length=80)
    broker: str = Field("", max_length=32)
    topic: str = Field(max_length=1000)
    payload: str = Field("", max_length=20000)
    qos: int = Field(0, ge=0, le=2)
    retain: bool = False


class Favorites(BaseModel):
    keys: list[str] = Field(max_length=200, description='"broker|topic"')


class RetentionIn(BaseModel):
    raw_days: int | None = None
    series_days: int | None = None
    bucket: int | None = None
    exceptions: list[dict] | None = Field(None, max_length=100)


class WatchIn(BaseModel):
    enabled: bool | None = None
    battery: int | None = None
    silence_factor: float | None = None
    silence_min: int | None = None
    regular_max: int | None = None
    notify: bool | None = None


class IgnoreIn(BaseModel):
    key: str = Field(max_length=300)
    on: bool = True


class SystemChange(BaseModel):
    mcp: bool | None = None


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    at: float | None = Field(None, description="a moment to look at (seconds since 1970); else guessed from the question")
    seconds: int = Field(300, ge=10, le=3600, description="how far around the moment")
    broker: str = Field("", max_length=32)
    language: str = Field("", max_length=5, description="de, en, fr or it; else the account's language")


class ExplainIn(BaseModel):
    broker: str = Field(max_length=32)
    topic: str = Field(max_length=1000)
    language: str = Field("", max_length=5, description="de, en, fr or it; else the account's language")


def _templates_load(path: Path) -> list[dict]:
    """The file is a plain list, not an object as elsewhere; a damaged one is no empty one."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as exc:
        raise DamagedFile(path, exc) from None
    with judging(path):
        found = json.loads(text)
    if not isinstance(found, list) or not all(isinstance(t, dict) for t in found):
        raise DamagedFile(path, "no list of templates")
    return found


def _provider_with_scheme(settings: Settings) -> OidcSettings | None:
    """What the environment says about the sign-in provider, if its address can be one. Versions before took
    over any text; an address without https:// never worked, but the security settings now refuse it as
    damaged, and nobody could sign in. So it is completed and switched off: the settings page shows it."""
    path = settings.data / "security.json"
    with lock_for(path):
        try:
            raw = read_json(path) or {}
        except DamagedFile:
            raw = {}                     # said and kept by whoever needs the file
        issuer = raw.get("oidc_issuer")
        if isinstance(issuer, str) and issuer and not issuer.startswith(("http://", "https://")):
            log.warning("the address of the sign-in provider had no https:// and is switched off; have a look at "
                        "Settings → Security")
            write_json(path, {**raw, "oidc_issuer": "https://" + issuer, "oidc_enabled": False})
    if settings.oidc.issuer and not settings.oidc.issuer.startswith(("http://", "https://")):
        log.warning("FUNK_OIDC_ISSUER does not start with https://, ignored")
        return None
    return settings.oidc


def _watchman(app: FastAPI, stop: threading.Event) -> None:
    """Every minute: who is offline, low on battery or silent? New findings and recoveries go to ntfy
    when that is switched on. The topic states are saved on the way."""
    known: dict[tuple[str, str], dict] = {}
    first, told = True, False
    while not stop.wait(5 if first else 60):
        try:
            app.state.hub.save()
            config = app.state.system.watch()
            devices = judge(build(app.state.hub), config)
            app.state.findings = [d.public() for d in devices if d.problems]
            if not config.enabled:
                known.clear()
                continue
            now = {(d.key, p["kind"]): {"name": d.name, "text": notices.problem(app.state.notify, p), "broker": d.broker}
                   for d in devices for p in d.problems}
            if not first and config.notify:
                for key, f in now.items():
                    if key not in known:
                        app.state.notify.send("", "watch.title", "watch.body", priority=4, tags="warning", **f)
                for key, f in known.items():
                    if key not in now:
                        app.state.notify.send("", "watch.ok.title", "watch.ok.body", priority=2,
                                              tags="white_check_mark", **{**f, "text": app.state.notify.text("prob.ok")})
            known, first, told = now, False, False
        except DamagedFile as exc:
            if not told:                 # once, not every minute
                log.error("the watchman rests: %s is damaged (%s)", exc.path, exc.why)
            told = True
        except Exception:
            log.exception("watchman failed")
    try:
        app.state.hub.save()
    except Exception:
        log.exception("saving the topic states failed")


def create_app(settings: Settings | None = None, background: bool = True) -> FastAPI:
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        stop = threading.Event()
        if background:
            Writer(app.state.storage, stop).start()
            threading.Thread(target=_watchman, args=(app, stop), daemon=True, name="funk-watch").start()
            threading.Thread(target=app.state.update_check.run, args=(stop,), daemon=True, name="funk-update").start()
            try:
                app.state.connections.sync()
            except DamagedFile as exc:
                log.error("no broker is listened to: %s is damaged (%s). Repair it or put it back from a backup, "
                          "then restart.", exc.path, exc.why)
        yield
        stop.set()
        app.state.changes.closing.set()          # open event streams end
        app.state.connections.stop()
        time.sleep(0.2)

    app = FastAPI(
        title="Funk!",
        version=__version__,
        description=("Listens to MQTT brokers, keeps what they say and shows it as topics, devices and a live log. "
                     "Sign in with the browser, or send the API key from *Settings → Connections* as "
                     "`Authorization: Bearer <key>`."),
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    only_one_process(settings.data)          # before the databases: a second process must not touch them
    app.state.system = SystemStore(settings.data / "system.json")
    storage = app.state.storage = Storage(settings.data, app.state.system.retention)
    hub = app.state.hub = Hub(storage)
    brokers = app.state.brokers = BrokerStore(settings.data / "brokers.json")
    try:
        if brokers.take_over(settings.mqtt_url):
            log.info("broker taken over from FUNK_MQTT_URL; manage it under Settings → Broker from now on")
    except DamagedFile as exc:
        log.error("%s is damaged (%s) and stays as it is", exc.path, exc.why)
    app.state.connections = Connections(brokers, hub)
    prepare(app, auth, settings.data, texts=notices.TEXTS, internal_networks=settings.internal_networks,
            api_token=settings.api_token, oidc=_provider_with_scheme(settings), admin_user=settings.admin_user,
            admin_password=settings.admin_password)
    app.state.prefs = PrefsStore(settings.data / "prefs.json")
    app.state.ai = AIService(settings.data / "ai.json")
    assistant = app.state.assistant = Assistant(app.state.ai, hub, storage, app.state.system.watch)
    app.state.findings = []
    templates_path = settings.data / "templates.json"

    def readable(user: User) -> list[str]:
        return [b.name for b in brokers.all() if user.can_read(b.name)]

    def writable(user: User) -> list[str]:
        return [b.name for b in brokers.all() if user.can_write(b.name)]

    def need_read(user: User, broker: str) -> None:
        if broker not in readable(user):
            raise HTTPException(status_code=404, detail="unknown broker")

    def need_write(user: User, broker: str) -> None:
        need_read(user, broker)
        if broker not in writable(user):
            raise HTTPException(status_code=403, detail="read-only for this broker")

    # ----------------------------------------------------------- public

    @app.get("/api/version", tags=["system"])
    def version():
        return {"name": "Funk!", "version": __version__}

    def more_me(request: Request, user: User) -> dict:
        prefs = app.state.prefs.get(user.name)
        return {"areas": readable(user), "write_areas": writable(user),
                "language": prefs["language"], "accent": prefs["accent"]}

    # sign-in, own account, accounts, security and API keys: the same in all apps
    add_routes(app, auth, more_me=more_me, language=lambda user: app.state.prefs.get(user.name)["language"],
               on_delete=app.state.prefs.forget, new_user=NewUser)
    add_prefs(app, auth)
    add_ai(app, auth)
    add_updates(app, auth, UpdateCheck("funk", __version__, settings.data, UPDATE_SERVICE))

    # ---------------------------------------------------------------- status and brokers

    @app.get("/api/status", tags=["system"])
    def status(user: User = Depends(current_user)):
        mine = readable(user)
        conn = hub.connected
        return {"version": __version__, "per_second": hub.per_second(),
                "brokers": [{**b.public(), "state": conn.get(b.name, {"ok": False, "error": "aus"})}
                            if user.is_admin else
                            {"name": b.name, "label": b.label or b.name, "color": b.color,
                             "write": user.can_write(b.name), "state": {"ok": conn.get(b.name, {}).get("ok", False)}}
                            for b in brokers.all() if b.name in mine],
                "topics": sum(1 for s in hub.snapshot() if s.broker in mine),
                "findings": len([f for f in app.state.findings if f["broker"] in mine]),
                "ai": app.state.ai.load().enabled, "stored": storage.written, "dropped": storage.dropped}

    @app.get("/api/brokers", tags=["brokers"])
    def broker_list(user: User = Depends(require_admin)):
        return [{**b.public(), "state": hub.connected.get(b.name, {"ok": False, "error": "aus"})} for b in brokers.all()]

    def _broker_error(exc: BrokerError) -> HTTPException:
        text = str(exc)
        return HTTPException(status_code=404 if "unknown" in text else 409 if "exists" in text else 400, detail=text)

    @app.post("/api/brokers", tags=["brokers"], status_code=201)
    def broker_create(body: BrokerIn, user: User = Depends(require_admin)):
        try:
            b = brokers.put(body.model_dump(exclude_unset=True), new=True)
        except (BrokerError, ValueError) as exc:
            raise _broker_error(BrokerError(str(exc))) from exc
        app.state.connections.sync()
        return b.public()

    @app.put("/api/brokers/{name}", tags=["brokers"])
    def broker_change(name: str, body: BrokerIn, user: User = Depends(require_admin)):
        data = body.model_dump(exclude_unset=True)
        data["name"] = name
        try:
            b = brokers.put(data, new=False)
        except (BrokerError, ValueError) as exc:
            raise _broker_error(BrokerError(str(exc))) from exc
        app.state.connections.sync()
        return b.public()

    @app.delete("/api/brokers/{name}", tags=["brokers"])
    def broker_delete(name: str, forget: bool = False, user: User = Depends(require_admin)):
        """Stop listening to a broker. ``forget`` also drops what Funk! knows of its topics (not the stored
        messages, they go with the retention)."""
        try:
            brokers.delete(name)
        except BrokerError as exc:
            raise _broker_error(exc) from exc
        app.state.connections.sync()
        if forget:
            hub.forget(name)
        for account in app.state.users.all():
            if name in account.areas:
                app.state.users.update(account.name, areas={a: r for a, r in account.areas.items() if a != name})
        return {"ok": True}

    # ---------------------------------------------------------------- topics

    @app.get("/api/topics", tags=["topics"])
    def topics(after: int = Query(0, ge=0, description="sequence number from the last answer; 0 = everything"),
               broker: str = Query("", max_length=32), user: User = Depends(current_user)):
        """Every topic with its last value – or, with ``after``, only those that changed since."""
        mine = readable(user)
        return hub.changed(after, [broker] if broker in mine else mine)

    @app.get("/api/topic", tags=["topics"])
    def topic_get(broker: str = Query(..., max_length=32), topic: str = Query(..., max_length=1000),
                  history: int = Query(30, ge=0, le=500), user: User = Depends(current_user)):
        """One topic: last and previous message in full, the numeric fields with a stored history, the newest messages."""
        need_read(user, broker)
        st = hub.get(broker, topic)
        if st is None:
            raise HTTPException(status_code=404, detail="unknown topic")
        out = st.public(full=True)
        out["fields"] = storage.fields(broker, topic)
        out["history"] = [{**h, "payload": text_of(h["payload"], 20000)}
                          for h in storage.history(broker, topic, limit=history)] if history else []
        out["write"] = user.can_write(broker)
        return out

    @app.get("/api/history", tags=["topics"])
    def history_get(broker: str = Query(..., max_length=32), topic: str = Query(..., max_length=1000),
                    since: float = 0, until: float | None = None, limit: int = Query(200, ge=1, le=5000),
                    user: User = Depends(current_user)):
        """Stored messages of one topic, newest first."""
        need_read(user, broker)
        return [{**h, "payload": text_of(h["payload"], 20000)} for h in storage.history(broker, topic, since, until, limit)]

    @app.get("/api/series", tags=["topics"])
    def series_get(broker: str = Query(..., max_length=32), topic: str = Query(..., max_length=1000),
                   field: str = Query("", max_length=200), hours: float = Query(24, gt=0, le=24 * 400),
                   width: int = Query(0, ge=0, le=86400), user: User = Depends(current_user)):
        """Averages of a numeric field (empty field = the payload itself is the number)."""
        need_read(user, broker)
        until = time.time()
        if not width:
            width = 0 if hours <= 48 else 3600 if hours <= 24 * 31 else 6 * 3600
        return storage.series(broker, topic, field, until - hours * 3600, until, width)

    @app.get("/api/live", tags=["topics"])
    def live(after: int = Query(0, ge=0), limit: int = Query(300, ge=1, le=2000), user: User = Depends(current_user)):
        """The newest messages after a sequence number (from memory, the last few thousand)."""
        out = hub.live(after, readable(user), limit)
        out["per_minute"] = hub.per_minute(60)
        return out

    @app.get("/api/stream", tags=["topics"])
    def stream(since: float = Query(..., description="seconds since 1970"), until: float | None = None,
               broker: str = Query("", max_length=32), pattern: str = Query("", max_length=1000),
               contains: str = Query("", max_length=200), limit: int = Query(500, ge=1, le=5000),
               oldest_first: bool = False, user: User = Depends(current_user)):
        """Stored messages in a time range, filtered by broker, topic pattern (+ and #) and text."""
        mine = readable(user)
        if broker and broker not in mine:
            raise HTTPException(status_code=404, detail="unknown broker")
        rows = storage.stream(since, until or time.time(), broker=broker, pattern=pattern, contains=contains,
                              limit=limit, newest_first=not oldest_first)
        return [{**r, "payload": text_of(r["payload"], 4000)} for r in rows if r["broker"] in mine]

    @app.get("/api/devices", tags=["devices"])
    def devices(user: User = Depends(current_user)):
        """Devices recognised from Zigbee2MQTT, Frigate and the topic structure, problems first."""
        config = app.state.system.watch()
        return [d.public() for d in judge(build(hub, readable(user)), config)]

    # ---------------------------------------------------------------- sending

    @app.post("/api/publish", tags=["send"])
    def publish(body: PublishIn, user: User = Depends(current_user)):
        """Send a message. Needs the write right on the broker."""
        need_write(user, body.broker)
        try:
            app.state.connections.publish(body.broker, body.topic, body.payload.encode("utf-8"), body.qos, body.retain)
        except BrokerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        log.info("%s sent to %s:%s (%d bytes, retain=%s)", user.name, body.broker, body.topic, len(body.payload), body.retain)
        return {"ok": True}

    @app.post("/api/retained/clear", tags=["send"])
    def clear_retained(body: ClearIn, user: User = Depends(current_user)):
        """Delete retained messages: an empty retained message to the topic (and, with ``below``, to every
        retained topic under it). The broker then forgets them."""
        need_write(user, body.broker)
        base = body.topic.rstrip("/")
        targets = [s.topic for s in hub.snapshot() if s.broker == body.broker and s.retain and s.payload
                   and (s.topic == base or body.below and s.topic.startswith(base + "/"))]
        if not targets and not body.below:
            targets = [base]
        done = 0
        for topic in targets[:5000]:
            try:
                app.state.connections.publish(body.broker, topic, b"", 0, True)
                done += 1
            except BrokerError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
        log.info("%s cleared %d retained messages under %s:%s", user.name, done, body.broker, base)
        return {"cleared": done, "topics": targets[:200]}

    @app.post("/api/forget", tags=["topics"])
    def forget(body: ForgetIn, user: User = Depends(current_user)):
        """Take a topic (or a branch) out of the tree, e.g. a device that is gone. Nothing is sent to the
        broker; if the topic speaks again, it comes back."""
        need_write(user, body.broker)
        base = body.topic.rstrip("/")
        n = 0
        for s in hub.snapshot():
            if s.broker == body.broker and (s.topic == base or body.below and s.topic.startswith(base + "/")):
                n += hub.forget(body.broker, s.topic)
        return {"forgotten": n}

    @app.get("/api/templates", tags=["send"])
    def templates_list(user: User = Depends(current_user)):
        mine = readable(user)
        return [t for t in _templates_load(templates_path) if not t.get("broker") or t["broker"] in mine]

    @app.put("/api/templates", tags=["send"])
    def templates_put(body: list[Template], user: User = Depends(current_user)):
        """Replace the list of templates for sending (shared by everybody who may send)."""
        if not writable(user):
            raise HTTPException(status_code=403, detail="read-only")
        if len(body) > MAX_TEMPLATES:
            raise HTTPException(status_code=400, detail="too many templates")
        data = [t.model_dump() for t in body if t.name.strip() and t.topic.strip()]
        with lock_for(templates_path):
            _templates_load(templates_path)          # a damaged list is not replaced
            write_json(templates_path, data)
        return data

    @app.get("/api/favorites", tags=["topics"])
    def favorites_get(user: User = Depends(current_user)):
        return app.state.prefs.pins(user.name)

    @app.put("/api/favorites", tags=["topics"])
    def favorites_put(body: Favorites, user: User = Depends(current_user)):
        have = set(app.state.prefs.pins(user.name))
        for key in have - set(body.keys):
            app.state.prefs.pin(user.name, key, False)
        for key in body.keys:
            if key not in have:
                try:
                    app.state.prefs.pin(user.name, key, True)
                except ValueError as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc
        return app.state.prefs.set_pins(user.name, body.keys)

    # ---------------------------------------------------------------- settings

    @app.get("/api/retention", tags=["settings"])
    def retention_get(user: User = Depends(require_admin)):
        from dataclasses import asdict
        return {**asdict(app.state.system.retention()), "sizes": storage.sizes(), "per_second": hub.per_second()}

    @app.put("/api/retention", tags=["settings"])
    def retention_put(body: RetentionIn, user: User = Depends(require_admin)):
        try:
            app.state.system.set_retention(body.model_dump(exclude_unset=True))
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return retention_get(user)

    @app.get("/api/retention/busiest", tags=["settings"])
    def retention_busiest(hours: int = Query(24, ge=1, le=168), user: User = Depends(require_admin)):
        """The topics that take the most room – candidates for an exception."""
        return storage.busiest(hours)

    @app.post("/api/retention/purge", tags=["settings"])
    def retention_purge(user: User = Depends(require_admin)):
        """Forget now what is older than allowed (otherwise this happens by itself every six hours)."""
        return storage.purge()

    @app.get("/api/watch", tags=["settings"])
    def watch_get(user: User = Depends(require_admin)):
        from dataclasses import asdict
        return asdict(app.state.system.watch())

    @app.put("/api/watch", tags=["settings"])
    def watch_put(body: WatchIn, user: User = Depends(require_admin)):
        try:
            app.state.system.set_watch(body.model_dump(exclude_unset=True))
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return watch_get(user)

    @app.post("/api/watch/ignore", tags=["devices"])
    def watch_ignore(body: IgnoreIn, user: User = Depends(current_user)):
        """Never report this device again (or again, with ``on: false``)."""
        if not writable(user):
            raise HTTPException(status_code=403, detail="read-only")
        ignored = [k for k in app.state.system.watch().ignored if k != body.key]
        if body.on:
            ignored.append(body.key)
        app.state.system.set_watch({"ignored": ignored})
        return {"ignored": ignored}

    @app.get("/api/system/settings", tags=["system"])
    def get_system_settings(user: User = Depends(require_admin)):
        return app.state.system.public()

    @app.put("/api/system/settings", tags=["system"])
    def put_system_settings(body: SystemChange, user: User = Depends(require_admin)):
        if body.mcp is not None:
            app.state.system.set_mcp(body.mcp)
        return app.state.system.public()

    @app.get("/api/system/info", tags=["system"])
    def system_info(user: User = Depends(require_admin)):
        return {"version": __version__, "sizes": storage.sizes(), "topics": len(hub.snapshot()),
                "stored": storage.written, "dropped": storage.dropped, "waiting": storage.queue.qsize(),
                "per_second": hub.per_second(), "data": str(settings.data)}

    # ---------------------------------------------------------------- AI

    @app.post("/api/ask", tags=["ai"])
    def ask(body: AskIn, user: User = Depends(current_user)):
        """A question in plain words about what is going on – "Warum ging um 7:10 das Küchenlicht nicht an?".
        The AI gets the devices, the last values and, for a moment in time, the messages around it."""
        mine = readable(user)
        scope = [body.broker] if body.broker in mine else mine
        try:
            return assistant.ask(body.question, scope, body.at, body.seconds,
                                 language=body.language or app.state.prefs.get(user.name)["language"])
        except AIError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/explain", tags=["ai"])
    def explain(body: ExplainIn, user: User = Depends(current_user)):
        """Let the AI explain a topic and its last message."""
        need_read(user, body.broker)
        try:
            return assistant.explain(body.broker, body.topic,
                                     language=body.language or app.state.prefs.get(user.name)["language"])
        except AIError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    from .mcp import mount_mcp
    mount_mcp(app, readable, writable)

    # MQTT traffic is not reported there: it comes by polling ``/api/topics`` and ``/api/live``
    add_changes(app, auth, ROUTE_TOPICS, topics="favorites, topics, settings")
    add_shield(app, auth, keys_from_anywhere=True)
    add_limits(app, max_mb=settings.max_upload_mb, trusted_proxies=settings.trusted_proxies)
    add_look(app)
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="ui")

    return app
