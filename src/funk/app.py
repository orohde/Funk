"""The web application: API and UI."""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from . import __version__, outbound
from .versionspruefung import UpdateCheck
from .ai import AIError, AIService
from .changes import Changes, topics_for
from .apikeys import ApiKeyStore, KeyError_
from .assistant import Assistant
from .auth import (User, client_ip, cookie_name, current_user, is_external, is_https,
                   require_admin, session_token)
from .brokers import BrokerError, BrokerStore, Connections
from .config import Settings, load_settings
from .devices import build, judge
from .hub import Hub, text_of
from .prefs import PrefsStore
from .oidc import Oidc, OidcError, OidcSettings
from .security import (
    BodyLimit, DEFAULT_INTERNAL, LoginGuard, Networks, Notifier, SecurityStore, SessionStore, describe_agent,
    normalise_networks, otpauth_uri, qr_data_uri)
from .storage import Storage, Writer
from .system import SystemStore
from .users import UserError, UserStore

log = logging.getLogger("funk")
STATIC = Path(__file__).parent / "static"
MAX_TEMPLATES = 200


class SetupIn(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=1000)
    display_name: str = Field("", max_length=100)


class Login(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=1000)
    code: str | None = Field(None, max_length=20, description="second factor: app code or recovery code")


class PasswordConfirm(BaseModel):
    password: str = Field(max_length=1000)


class CodeIn(BaseModel):
    code: str = Field(max_length=20)


class TotpOff(BaseModel):
    password: str = Field(max_length=1000)
    code: str = Field(max_length=20)


class SecurityChange(BaseModel):
    internal_networks: str | None = Field(None, max_length=2000)
    require_2fa_external: bool | None = None
    require_2fa_internal: bool | None = None
    min_password: int | None = None
    ntfy_url: str | None = Field(None, max_length=500)
    ntfy_token: str | None = Field(None, max_length=200)
    clear_ntfy_token: bool = False
    notify_external_login: bool | None = None
    notify_lockout: bool | None = None
    notify_2fa_changes: bool | None = None
    oidc_enabled: bool | None = None
    oidc_issuer: str | None = Field(None, max_length=500)
    oidc_client_id: str | None = Field(None, max_length=200)
    oidc_client_secret: str | None = Field(None, max_length=500)
    clear_oidc_secret: bool = False
    oidc_name: str | None = Field(None, max_length=60)
    oidc_auto_create: bool | None = None


class MyPrefs(BaseModel):
    language: str | None = Field(None, max_length=5)
    accent: str | None = Field(None, max_length=20, description="colour of the look: one of palette.css, '' = the app's own")
    tree_open: list[str] | None = Field(None, max_length=5000)


class NewUser(BaseModel):
    name: str
    password: str
    display_name: str = ""
    is_admin: bool = False
    areas: dict[str, str] = Field(default_factory=dict, description="broker -> read|write (write = may send)")


class UserChange(BaseModel):
    display_name: str | None = None
    password: str | None = None
    is_admin: bool | None = None
    areas: dict[str, str] | None = None
    reset_totp: bool = False
    sign_out: bool = False


class ApiKeyIn(BaseModel):
    name: str = Field(max_length=60)
    right: str = Field("write", pattern="^(read|write)$")


class ApiKeyChange(BaseModel):
    name: str | None = Field(None, max_length=60)
    right: str | None = Field(None, pattern="^(read|write)$")


class PasswordChange(BaseModel):
    old: str
    new: str


class AIChange(BaseModel):
    enabled: bool | None = None
    provider: str | None = Field(None, max_length=20)
    model: str | None = Field(None, max_length=120)
    base_url: str | None = Field(None, max_length=300)
    api_key: str | None = Field(None, max_length=300)
    clear_key: bool | None = None
    monthly_limit_usd: float | None = None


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


class UpdateSwitch(BaseModel):
    on: bool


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
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return []
    return raw if isinstance(raw, list) else []


def _watchman(app: FastAPI, stop: threading.Event) -> None:
    """Every minute: who is offline, low on battery or silent? New findings and recoveries go to ntfy
    when that is switched on. The topic states are saved on the way."""
    known: dict[tuple[str, str], dict] = {}
    first = True
    while not stop.wait(5 if first else 60):
        try:
            app.state.hub.save()
            config = app.state.system.watch()
            devices = judge(build(app.state.hub), config)
            app.state.findings = [d.public() for d in devices if d.problems]
            if not config.enabled:
                known.clear()
                continue
            now = {(d.key, p["kind"]): {"name": d.name, "text": app.state.notify.problem(p), "broker": d.broker}
                   for d in devices for p in d.problems}
            if not first and config.notify:
                for key, f in now.items():
                    if key not in known:
                        app.state.notify.send("", "watch.title", "watch.body", priority=4, tags="warning", **f)
                for key, f in known.items():
                    if key not in now:
                        app.state.notify.send("", "watch.ok.title", "watch.ok.body", priority=2,
                                              tags="white_check_mark", **{**f, "text": app.state.notify.text("prob.ok")})
            known, first = now, False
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
            app.state.connections.sync()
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
    app.state.system = SystemStore(settings.data / "system.json")
    app.state.update_check = UpdateCheck("funk", __version__, settings.data)
    storage = app.state.storage = Storage(settings.data, app.state.system.retention)
    hub = app.state.hub = Hub(storage)
    brokers = app.state.brokers = BrokerStore(settings.data / "brokers.json")
    if brokers.take_over(settings.mqtt_url):
        log.info("broker taken over from FUNK_MQTT_URL; manage it under Settings → Broker from now on")
    app.state.connections = Connections(brokers, hub)
    app.state.users = UserStore(settings.users_path)
    app.state.sessions = SessionStore(settings.data / "sessions.json")
    app.state.security = SecurityStore(settings.data / "security.json")
    app.state.users.min_password = lambda: app.state.security.load().min_password
    app.state.notify = Notifier(app.state.security)
    app.state.networks = Networks(app.state.security.load().internal_networks or settings.internal_networks)
    app.state.apikeys = ApiKeyStore(settings.data / "apikeys.json")
    if app.state.security.import_api_token(settings.api_token):
        log.info("API key taken over from FUNK_API_TOKEN; manage it under Settings → Connections from now on")
    old = app.state.security.load().api_token
    if old:
        app.state.apikeys.take_over(old, "Schlüssel aus der Umgebung")
        app.state.security.set_api_token("")
    app.state.guard = LoginGuard()
    if app.state.security.import_oidc(settings.oidc):
        log.info("sign-in provider taken over from FUNK_OIDC_*; manage it under Settings → Security from now on")

    def _provider() -> OidcSettings:
        c = app.state.security.load()
        if not c.oidc_enabled:
            return OidcSettings()
        return OidcSettings(issuer=c.oidc_issuer, client_id=c.oidc_client_id, client_secret=c.oidc_client_secret,
                            name=c.oidc_name or "Pocket ID", auto_create=c.oidc_auto_create)

    app.state.oidc = Oidc(_provider)
    app.state.prefs = PrefsStore(settings.data / "prefs.json")
    app.state.ai = AIService(settings.data / "ai.json")
    assistant = app.state.assistant = Assistant(app.state.ai, hub, storage, app.state.system.watch)
    app.state.findings = []
    app.state.changes = Changes()
    templates_path = settings.data / "templates.json"

    if app.state.users.bootstrap(settings.admin_user, settings.admin_password):
        log.info("created first administrator %r from the environment", settings.admin_user)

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

    @app.post("/api/login", tags=["auth"])
    def login(body: Login, request: Request, response: Response):
        name = body.username.strip().lower()
        external = is_external(request)
        ip = client_ip(request)
        guard: LoginGuard = app.state.guard

        def refuse(status: int, detail: str, count: bool = True):
            if count:
                failures, seconds = guard.fail(name, external)
                if seconds and failures % 5 == 0:
                    app.state.notify.send(
                        "notify_lockout", "lock.title", "lock.body", priority=4, tags="warning",
                        user=name, count=failures, ip=ip, minutes=max(1, seconds // 60),
                        where=app.state.notify.text("where.ext" if external else "where.int"))
            raise HTTPException(status_code=status, detail=detail)

        wait = guard.begin(name, external)
        if wait:
            raise HTTPException(status_code=429, detail="locked", headers={"Retry-After": str(wait)})
        try:
            account = app.state.users.authenticate(name, body.password)
            if not account:
                refuse(401, "invalid credentials")
            policy = app.state.security.load()
            if external and policy.require_2fa_external and not account.has_totp:
                refuse(403, "second factor required outside", count=False)
            mfa = False
            if account.has_totp and (external or policy.require_2fa_internal or body.code):
                if not body.code:
                    raise HTTPException(status_code=401, detail="code required")
                kind = app.state.users.second_factor(name, body.code)
                if not kind:
                    refuse(401, "invalid code")
                mfa = True
                if kind == "recovery":
                    left = app.state.users.get(name).public()["recovery_left"]
                    app.state.notify.send("notify_2fa_changes", "recovery.title", "recovery.body",
                                          priority=4, tags="key", user=name, left=left, ip=ip)
            guard.success(name, external)
            agent = request.headers.get("user-agent", "")
            token = app.state.sessions.create(name, ip=ip, agent=agent, external=external, mfa=mfa)
            response.set_cookie(
                cookie_name(request), token, max_age=SessionStore.max_age(external),
                httponly=True, samesite="lax", secure=is_https(request), path="/",
            )
            if external:
                app.state.notify.send("notify_external_login", "external.title", "external.body",
                                      user=name, ip=ip, agent=describe_agent(agent))
            return account.public()
        finally:
            guard.end(name, external)

    @app.get("/api/setup", tags=["auth"])
    def setup_state(request: Request):
        """Is this a fresh installation without any account? Then the first administrator is created here.
        `provider` names the sign-in provider (Pocket ID …) if one is set up, else it is null."""
        oidc: Oidc = app.state.oidc
        return {"needed": not app.state.users.all(), "home": not is_external(request),
                "provider": oidc.settings.name if oidc.enabled else None}

    def _callback_url(request: Request) -> str:
        scheme = "https" if is_https(request) else request.url.scheme
        host = request.headers.get("host", request.url.netloc)
        return f"{scheme}://{host}/api/oidc/callback"

    def _back(reason: str = "") -> RedirectResponse:
        return RedirectResponse("/" + (f"?oidc={reason}" if reason else ""), status_code=303)

    @app.get("/api/oidc/login", tags=["auth"], include_in_schema=False)
    def oidc_login(request: Request):
        """Off to the sign-in provider. If it does not answer, back to the own sign-in with a reason."""
        oidc: Oidc = app.state.oidc
        if not oidc.enabled:
            raise HTTPException(status_code=404, detail="no sign-in provider")
        try:
            return RedirectResponse(oidc.begin(_callback_url(request)), status_code=303)
        except OidcError as exc:
            log.warning("sign-in provider: %s", exc)
            return _back("unreachable")

    @app.get("/api/oidc/callback", tags=["auth"], include_in_schema=False)
    def oidc_callback(request: Request, code: str = "", state: str = "", error: str = ""):
        oidc: Oidc = app.state.oidc
        if not oidc.enabled:
            raise HTTPException(status_code=404, detail="no sign-in provider")
        if error or not code or not state:
            return _back("denied" if error == "access_denied" else "failed")
        try:
            claims = oidc.finish(state[:200], code[:2000])
        except OidcError as exc:
            log.warning("sign-in provider: %s", exc)
            return _back({"provider unreachable": "unreachable", "expired": "expired"}.get(str(exc), "failed"))
        username = str(claims.get("preferred_username") or "")
        display = str(claims.get("name") or claims.get("given_name") or username)
        account, how = app.state.users.from_provider(str(claims["sub"]), username, display,
                                                     create=oidc.settings.auto_create)
        if not account:
            log.info("sign-in provider: no account for %r", username)
            return _back("noaccount")
        if how != "known":
            log.info("sign-in provider: account %r %s", account.name, how)
        external = is_external(request)
        ip = client_ip(request)
        agent = request.headers.get("user-agent", "")
        # the provider asked for the passkey: that counts as the second factor
        token = app.state.sessions.create(account.name, ip=ip, agent=agent, external=external, mfa=True)
        response = _back()
        response.set_cookie(
            cookie_name(request), token, max_age=SessionStore.max_age(external),
            httponly=True, samesite="lax", secure=is_https(request), path="/",
        )
        if external:
            app.state.notify.send("notify_external_login", "external.title", "external.body",
                                  user=account.name, ip=ip, agent=describe_agent(agent))
        return response

    @app.post("/api/setup", tags=["auth"], status_code=201)
    def setup(body: SetupIn, request: Request, response: Response):
        """Create the first administrator – only while there is no account, and only from the home network."""
        if app.state.users.all():
            raise HTTPException(status_code=409, detail="already set up")
        if is_external(request):
            raise HTTPException(status_code=403, detail="first setup only from the home network")
        try:
            account = app.state.users.create(body.username, body.password, body.display_name,
                                             is_admin=True, only_if_empty=True)
        except UserError as exc:
            status = 409 if "already" in str(exc) else 400
            raise HTTPException(status_code=status, detail=str(exc)) from exc
        log.info("first administrator %r created on the setup page", account.name)
        token = app.state.sessions.create(account.name, ip=client_ip(request),
                                          agent=request.headers.get("user-agent", ""), external=False, mfa=False)
        response.set_cookie(
            cookie_name(request), token, max_age=SessionStore.max_age(False),
            httponly=True, samesite="lax", secure=is_https(request), path="/",
        )
        return account.public()

    @app.post("/api/logout", tags=["auth"])
    def logout(request: Request, response: Response):
        token = session_token(request)
        if token:
            app.state.sessions.revoke_token(token)
        response.delete_cookie(cookie_name(request), path="/", secure=is_https(request), httponly=True)
        return {"ok": True}

    # ------------------------------------------------------ the own account

    @app.get("/api/me", tags=["auth"])
    def me(request: Request, user: User = Depends(current_user)):
        account = app.state.users.get(user.name)
        prefs = app.state.prefs.get(user.name)
        return {"name": user.name, "display_name": user.display_name,
                "totp": bool(account and account.has_totp),
                "min_password": app.state.security.load().min_password,
                "recovery_left": account.public()["recovery_left"] if account else 0,
                "external": is_external(request),
                "is_admin": user.is_admin, "areas": readable(user), "write_areas": writable(user),
                "language": prefs["language"], "accent": prefs["accent"]}

    @app.put("/api/me/prefs", tags=["auth"])
    def put_my_prefs(body: MyPrefs, user: User = Depends(current_user)):
        """What follows the account from device to device: the language of the interface and the colour of the look."""
        if body.language is not None:
            try:
                app.state.prefs.set_language(user.name, body.language)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        if body.accent is not None:
            try:
                app.state.prefs.set_accent(user.name, body.accent)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        if body.tree_open is not None:
            app.state.prefs.set_tree_open(user.name, body.tree_open)
        return app.state.prefs.get(user.name)

    def confirm(name: str, request: Request, check) -> bool:
        """Password or code asked again while signed in: the same brake as at the sign-in."""
        guard: LoginGuard = app.state.guard
        external = is_external(request)
        wait = guard.begin(name, external)
        if wait:
            raise HTTPException(status_code=429, detail="locked", headers={"Retry-After": str(wait)})
        try:
            if check():
                return True
            guard.fail(name, external)
            return False
        finally:
            guard.end(name, external)

    @app.post("/api/me/password", tags=["auth"])
    def change_own_password(body: PasswordChange, request: Request, user: User = Depends(current_user)):
        if not confirm(user.name, request, lambda: app.state.users.authenticate(user.name, body.old)):
            raise HTTPException(status_code=403, detail="wrong password")
        try:
            app.state.users.update(user.name, password=body.new)
        except UserError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"ok": True, "signed_out": app.state.sessions.revoke(user.name, keep_token=session_token(request))}

    def _account_user(user: User):
        account = app.state.users.get(user.name)
        if not account:
            raise HTTPException(status_code=400, detail="only for personal accounts")
        return account

    @app.get("/api/me/sessions", tags=["auth"])
    def my_sessions(request: Request, user: User = Depends(current_user)):
        mine = app.state.sessions.get(session_token(request))
        return [{"id": s.id, "device": describe_agent(s.agent), "agent": s.agent, "ip": s.ip,
                 "created": s.created, "last_seen": s.last_seen, "expires": s.expires,
                 "external": s.external, "mfa": s.mfa, "current": bool(mine and mine.id == s.id)}
                for s in app.state.sessions.for_user(user.name)]

    @app.delete("/api/me/sessions/{session_id}", tags=["auth"])
    def end_session(session_id: str, user: User = Depends(current_user)):
        if not app.state.sessions.revoke(user.name, session_id=session_id):
            raise HTTPException(status_code=404, detail="unknown session")
        return {"ok": True}

    @app.post("/api/me/sessions/others", tags=["auth"])
    def end_other_sessions(request: Request, user: User = Depends(current_user)):
        return {"signed_out": app.state.sessions.revoke(user.name, keep_token=session_token(request))}

    @app.post("/api/me/totp/setup", tags=["auth"])
    def totp_setup(body: PasswordConfirm, request: Request, user: User = Depends(current_user)):
        account = _account_user(user)
        if not confirm(user.name, request, lambda: app.state.users.authenticate(user.name, body.password)):
            raise HTTPException(status_code=403, detail="wrong password")
        if account.has_totp:
            raise HTTPException(status_code=400, detail="second factor already on")
        secret = app.state.users.totp_begin(user.name)
        uri = otpauth_uri(secret, user.name)
        return {"secret": " ".join(secret[i:i + 4] for i in range(0, len(secret), 4)),
                "uri": uri, "qr": qr_data_uri(uri)}

    @app.post("/api/me/totp/enable", tags=["auth"])
    def totp_enable(body: CodeIn, request: Request, user: User = Depends(current_user)):
        _account_user(user)
        try:
            codes = app.state.users.totp_confirm(user.name, body.code)
        except UserError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        token = session_token(request)
        app.state.sessions.mark_mfa(token)
        app.state.sessions.revoke(user.name, keep_token=token)
        app.state.notify.send("notify_2fa_changes", "2fa.on.title", "2fa.on.body", tags="key", user=user.name)
        return {"recovery_codes": codes}

    @app.post("/api/me/totp/disable", tags=["auth"])
    def totp_disable(body: TotpOff, request: Request, user: User = Depends(current_user)):
        _account_user(user)
        if not confirm(user.name, request, lambda: app.state.users.authenticate(user.name, body.password)):
            raise HTTPException(status_code=403, detail="wrong password")
        if not confirm(user.name, request, lambda: app.state.users.second_factor(user.name, body.code)):
            raise HTTPException(status_code=400, detail="invalid code")
        app.state.users.totp_off(user.name)
        app.state.notify.send("notify_2fa_changes", "2fa.off.title", "2fa.off.body", priority=4,
                              tags="warning", user=user.name, by=user.name)
        return {"ok": True}

    @app.post("/api/me/totp/recovery", tags=["auth"])
    def totp_recovery(body: CodeIn, request: Request, user: User = Depends(current_user)):
        _account_user(user)
        if not confirm(user.name, request, lambda: app.state.users.second_factor(user.name, body.code) == "totp"):
            raise HTTPException(status_code=400, detail="invalid code")
        return {"recovery_codes": app.state.users.new_recovery(user.name)}

    # ------------------------------------------------------ security, keys, users

    @app.get("/api/security", tags=["security"])
    def get_security(request: Request, user: User = Depends(require_admin)):
        accounts = app.state.users.all()
        return {**app.state.security.load().public(), "api_keys": len(app.state.apikeys.all()),
                "without_2fa": [a.name for a in accounts if not a.has_totp],
                "networks_default": settings.internal_networks or ", ".join(DEFAULT_INTERNAL),
                "client_ip": client_ip(request), "oidc_callback": _callback_url(request),
                "oidc_linked": [a.name for a in accounts if a.oidc_sub]}

    @app.put("/api/security", tags=["security"])
    def put_security(body: SecurityChange, request: Request, user: User = Depends(require_admin)):
        changes = body.model_dump(exclude_unset=True)
        prefs = app.state.prefs.get(user.name) if user.name != "api" else {}
        if prefs.get("language") in ("de", "en"):
            changes["language"] = prefs["language"]
        if changes.get("require_2fa_external"):
            account = app.state.users.get(user.name)
            if account and not account.has_totp:
                raise HTTPException(status_code=400, detail="set up your own second factor first")
        if "internal_networks" in changes and changes["internal_networks"] is not None:
            try:
                spec = normalise_networks(changes["internal_networks"])
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            here = client_ip(request)
            if app.state.networks.is_internal(here) and not Networks(spec or settings.internal_networks).is_internal(here):
                raise HTTPException(status_code=400, detail=f"your own address {here} would no longer count as home")
        try:
            config = app.state.security.update(changes)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        app.state.networks = Networks(config.internal_networks or settings.internal_networks)
        app.state.oidc.forget()
        return get_security(request, user)

    @app.post("/api/security/oidc/test", tags=["security"])
    def test_oidc(user: User = Depends(require_admin)):
        """Ask the provider for its description with the saved address – does it answer, is it the right one?"""
        c = app.state.security.load()
        if not c.oidc_issuer:
            raise HTTPException(status_code=400, detail="no provider address")
        probe = Oidc(OidcSettings(issuer=c.oidc_issuer, client_id="-", client_secret="-"))
        try:
            meta = probe.metadata()
        except OidcError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return {"ok": True, "issuer": meta["issuer"]}

    def _key_error(exc: KeyError_):
        return HTTPException(status_code=404 if "unknown" in str(exc) else 409 if "exists" in str(exc) else 400,
                             detail=str(exc))

    @app.get("/api/security/api-keys", tags=["security"])
    def list_api_keys(user: User = Depends(require_admin)):
        """All API keys with name, right and when they were made and last used – never the key itself."""
        return [k.public() for k in app.state.apikeys.all()]

    @app.post("/api/security/api-keys", tags=["security"], status_code=201)
    def new_api_key(body: ApiKeyIn, user: User = Depends(require_admin)):
        """A new key. ``token`` is in this answer only – it is stored as a hash and cannot be shown again."""
        try:
            key, token = app.state.apikeys.create(body.name, body.right)
        except KeyError_ as exc:
            raise _key_error(exc) from exc
        return {**key.public(), "token": token}

    @app.patch("/api/security/api-keys/{key_id}", tags=["security"])
    def change_api_key(key_id: str, body: ApiKeyChange, user: User = Depends(require_admin)):
        try:
            return app.state.apikeys.change(key_id, body.name, body.right).public()
        except KeyError_ as exc:
            raise _key_error(exc) from exc

    @app.post("/api/security/api-keys/{key_id}/renew", tags=["security"])
    def renew_api_key(key_id: str, user: User = Depends(require_admin)):
        try:
            key, token = app.state.apikeys.renew(key_id)
        except KeyError_ as exc:
            raise _key_error(exc) from exc
        return {**key.public(), "token": token}

    @app.delete("/api/security/api-keys/{key_id}", tags=["security"])
    def delete_api_key(key_id: str, user: User = Depends(require_admin)):
        try:
            app.state.apikeys.delete(key_id)
        except KeyError_ as exc:
            raise _key_error(exc) from exc
        return {"ok": True}

    @app.post("/api/security/test", tags=["security"])
    def test_security(user: User = Depends(require_admin)):
        error = app.state.notify.send("", "test.title", "test.body", wait=True, tags="white_check_mark")
        if error:
            raise HTTPException(status_code=400, detail=error)
        return {"ok": True}

    @app.get("/api/users", tags=["users"])
    def list_users(user: User = Depends(require_admin)):
        return [u.public() for u in app.state.users.all()]

    @app.post("/api/users", tags=["users"], status_code=201)
    def create_user(body: NewUser, user: User = Depends(require_admin)):
        try:
            return app.state.users.create(**body.model_dump()).public()
        except UserError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/api/users/{name}", tags=["users"])
    def update_user(name: str, body: UserChange, user: User = Depends(require_admin)):
        if name == user.name and body.is_admin is False:
            raise HTTPException(status_code=400, detail="cannot remove your own admin role")
        changes = body.model_dump(exclude_unset=True)
        reset_totp = changes.pop("reset_totp", False)
        sign_out = changes.pop("sign_out", False)
        try:
            account = app.state.users.update(name, **changes)
            if reset_totp and account.has_totp:
                app.state.users.totp_off(name)
                app.state.notify.send("notify_2fa_changes", "2fa.off.title", "2fa.off.body", priority=4,
                                      tags="warning", user=name, by=user.name)
        except UserError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if (sign_out or changes.get("password") or reset_totp) and name != user.name:
            app.state.sessions.revoke(name)
        return app.state.users.get(name).public()

    @app.delete("/api/users/{name}", tags=["users"])
    def delete_user(name: str, user: User = Depends(require_admin)):
        if name == user.name:
            raise HTTPException(status_code=400, detail="cannot delete yourself")
        try:
            app.state.users.delete(name)
        except UserError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        app.state.prefs.forget(name)
        app.state.sessions.revoke(name)
        return {"ok": True}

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
        tmp = templates_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, templates_path)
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

    @app.get("/api/update", tags=["system"])
    def get_update(user: User = Depends(current_user)):
        """Update check (version.worldgate.de): installed and newest version. Only admins see the details."""
        info = app.state.update_check.public()
        return info if user.is_admin else {"installed": info["installed"]}

    @app.put("/api/update", tags=["system"])
    def put_update(body: UpdateSwitch, user: User = Depends(require_admin)):
        if app.state.update_check.public()["locked"]:
            raise HTTPException(status_code=409, detail="switched off by VERSIONSPRUEFUNG=0")
        return app.state.update_check.set_enabled(body.on)

    @app.post("/api/update/check", tags=["system"])
    def check_update(user: User = Depends(require_admin)):
        if not app.state.update_check.enabled():
            raise HTTPException(status_code=409, detail="update check is switched off")
        return app.state.update_check.check()

    @app.get("/api/system/info", tags=["system"])
    def system_info(user: User = Depends(require_admin)):
        return {"version": __version__, "sizes": storage.sizes(), "topics": len(hub.snapshot()),
                "stored": storage.written, "dropped": storage.dropped, "waiting": storage.queue.qsize(),
                "per_second": hub.per_second(), "data": str(settings.data)}

    # ---------------------------------------------------------------- AI

    @app.get("/api/ai", tags=["ai"])
    def get_ai(user: User = Depends(require_admin)):
        return app.state.ai.load().public()

    @app.put("/api/ai", tags=["ai"])
    def put_ai(body: AIChange, user: User = Depends(require_admin)):
        try:
            return app.state.ai.update(body.model_dump(exclude_unset=True)).public()
        except (AIError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ai/test", tags=["ai"])
    def test_ai(user: User = Depends(require_admin)):
        try:
            done = app.state.ai.complete("Antworte mit genau einem Wort.", "Sag: bereit", max_tokens=200, force=True)
            return {"ok": True, "model": done.model, "seconds": done.seconds, "text": done.text.strip()[:80]}
        except AIError as exc:
            return {"ok": False, "error": str(exc)}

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

    # ---------------------------------------------------------------- layers

    @app.middleware("http")
    async def same_origin_only(request: Request, call_next):
        """Changes only from pages of this very host (protection against cross-site requests)."""
        with_key = request.headers.get("authorization", "").startswith("Bearer ")
        if request.method not in ("GET", "HEAD", "OPTIONS") and request.url.path.startswith("/api/") and not with_key:
            site = request.headers.get("sec-fetch-site")
            origin = request.headers.get("origin")
            refused = False
            if site:
                refused = site not in ("same-origin", "none")
            elif origin and origin != "null":
                host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
                refused = origin.split("://", 1)[-1].rstrip("/") != host.split(",")[0].strip()
            elif origin == "null":
                refused = True
            if refused:
                return JSONResponse({"detail": "cross-site request refused"}, status_code=403)
        return await call_next(request)

    @app.middleware("http")
    async def report_changes(request: Request, call_next):
        """Every successful write tells the open pages what to reload (see changes.py)."""
        response = await call_next(request)
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and response.status_code < 400:
            topics = topics_for(request.url.path)
            if topics:
                app.state.changes.notify(*topics, origin=request.headers.get("x-client-id", ""))
        return response

    @app.get("/api/events", tags=["system"])
    async def events(request: Request, user: User = Depends(current_user)):
        """Server-Sent Events: `change` with the topics (favorites, topics, settings) after every write
        by a person, also from other pages, the API and MCP; `resync` when the page should reload all.
        MQTT traffic is not reported here – it comes by polling ``/api/topics`` and ``/api/live``.
        Only topics, never messages: each page reloads with its own rights."""
        return StreamingResponse(
            app.state.changes.stream(request.headers.get("last-event-id"), request.is_disconnected),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
        )

    @app.middleware("http")
    async def no_stale_ui(request: Request, call_next):
        """The UI must always be revalidated, otherwise a deploy shows the old version."""
        response = await call_next(request)
        if not request.url.path.startswith("/api/") or "cache-control" not in response.headers:
            response.headers["Cache-Control"] = "no-cache"
        return response

    outbound.install()

    @app.middleware("http")
    async def docs_for_members(request: Request, call_next):
        """The API description is for those who may use the API: signed in, or with a key."""
        if request.url.path.startswith(("/api/docs", "/api/openapi.json", "/api/redoc")):
            try:
                current_user(request)
            except HTTPException as exc:
                return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
        return await call_next(request)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        headers = response.headers
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        headers.setdefault("Referrer-Policy", "same-origin")
        if "content-security-policy" not in headers:
            headers["Content-Security-Policy"] = "frame-ancestors 'self'"
        return response

    app.add_middleware(BodyLimit, limit=max(1, settings.max_upload_mb) * 1024 * 1024)
    app.add_middleware(ProxyHeadersMiddleware,
                       trusted_hosts=settings.trusted_proxies or ", ".join(DEFAULT_INTERNAL))
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="ui")

    return app
