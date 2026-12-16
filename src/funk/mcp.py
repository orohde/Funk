"""MCP endpoint: the brokers, topics and devices as tools for an AI assistant.

The same JSON-RPC over HTTP as in the other apps of the family ("streamable HTTP", answered with plain
JSON). The API key from *Settings → Connections* goes along as ``Authorization: Bearer <key>``; a
reading key gets the reading tools only. Off until an administrator switches it on.
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any, Callable

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from . import __version__
from .auth import User, current_user
from .brokers import BrokerError
from .devices import build, judge
from .hub import text_of
from .storage import topic_matches

PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")

INSTRUCTIONS = (
    "Funk! listens to the MQTT brokers of a smart home (Zigbee2MQTT, Frigate, Home Assistant, smoke alarms …) "
    "and keeps what they say. A broker has a short name (list_brokers); every topic belongs to one broker. "
    "Times are local (Europe/Berlin) and can be given as 'YYYY-MM-DD HH:MM[:SS]', 'HH:MM' (today) or as "
    "seconds since 1970. Messages are stored in full for some days, numbers as averages for longer. "
    "Start with list_devices to see what is wrong, find_topics to look for a topic, get_topic for its value "
    "and history, messages_around to see what happened at a moment. publish and clear_retained change the "
    "real house: only use them when the user asks for it."
)


class ToolError(Exception):
    pass


def _text(value: Any) -> dict:
    return {"type": "text", "text": value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1)}


def _schema(properties: dict, required: tuple[str, ...] = ()) -> dict:
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


def _when(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S") if ts else ""


def parse_time(value, default: float | None = None) -> float:
    if value in (None, ""):
        if default is None:
            raise ToolError("time missing")
        return default
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    try:
        return float(text)
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).timestamp()
        except ValueError:
            continue
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            t = datetime.strptime(text, fmt)
            now = datetime.now()
            moment = now.replace(hour=t.hour, minute=t.minute, second=t.second, microsecond=0).timestamp()
            return moment - 86400 if moment > time.time() + 60 else moment
        except ValueError:
            continue
    raise ToolError(f"cannot read the time {text!r}")


_BROKER = {"type": "string", "description": "Broker name from list_brokers; may be left out when there is only one."}
_TOPIC = {"type": "string", "description": "The full topic, e.g. \"zigbee2mqtt/Deckenlicht Küche\"."}
_TIME = {"type": ["string", "number"], "description": "'YYYY-MM-DD HH:MM[:SS]', 'HH:MM' (today) or seconds since 1970."}


def build_tools(app: FastAPI, readable: Callable, writable: Callable) -> dict[str, dict]:
    hub = app.state.hub
    storage = app.state.storage

    def pick(user: User, broker: str = "") -> str:
        mine = readable(user)
        if broker:
            if broker not in mine:
                raise ToolError(f"unknown broker {broker!r}; known: {', '.join(mine)}")
            return broker
        if len(mine) == 1:
            return mine[0]
        raise ToolError(f"name the broker: {', '.join(mine)}")

    def list_brokers(user: User):
        mine = readable(user)
        return [{"name": b.name, "label": b.label or b.name, "connected": hub.connected.get(b.name, {}).get("ok", False),
                 "may_send": b.name in writable(user),
                 "topics": sum(1 for s in hub.snapshot() if s.broker == b.name)}
                for b in app.state.brokers.all() if b.name in mine]

    def find_topics(user: User, search: str = "", pattern: str = "", broker: str = "", limit: int = 50):
        mine = [pick(user, broker)] if broker else readable(user)
        needle = search.lower().strip()
        found = []
        for s in hub.snapshot():
            if s.broker not in mine:
                continue
            if pattern and not topic_matches(pattern, s.topic):
                continue
            if needle and needle not in s.topic.lower() and needle not in text_of(s.payload, 400).lower():
                continue
            found.append(s)
        found.sort(key=lambda s: -s.ts)
        limit = max(1, min(int(limit), 500))
        return {"total": len(found), "topics": [{"broker": s.broker, "topic": s.topic, "value": text_of(s.payload, 200),
                                                 "last": _when(s.ts), "retain": s.retain, "messages": s.count}
                                                for s in found[:limit]]}

    def get_topic(user: User, topic: str, broker: str = "", history: int = 10):
        b = pick(user, broker)
        st = hub.get(b, topic)
        if st is None:
            raise ToolError("unknown topic (find_topics lists the known ones)")
        out = {"broker": b, "topic": topic, "value": text_of(st.payload, 20000), "last": _when(st.ts),
               "previous": text_of(st.prev, 4000) if st.prev is not None else None, "previous_at": _when(st.prev_ts),
               "retain": st.retain, "qos": st.qos, "messages": st.count, "first_seen": _when(st.first_ts),
               "usual_interval_seconds": round(st.interval) if st.interval else None,
               "numeric_fields": storage.fields(b, topic)}
        n = max(0, min(int(history), 200))
        if n:
            out["history"] = [{"at": _when(h["ts"]), "value": text_of(h["payload"], 2000)}
                              for h in storage.history(b, topic, limit=n)]
        return out

    def messages_around(user: User, at, seconds: int = 120, pattern: str = "", contains: str = "", broker: str = "",
                        limit: int = 200):
        moment = parse_time(at)
        seconds = max(1, min(int(seconds), 6 * 3600))
        mine = [pick(user, broker)] if broker else readable(user)
        rows = storage.stream(moment - seconds, moment + seconds, pattern=pattern, contains=contains,
                              limit=max(1, min(int(limit), 2000)), newest_first=False)
        return [{"at": datetime.fromtimestamp(r["ts"]).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3], "broker": r["broker"],
                 "topic": r["topic"], "value": text_of(r["payload"], 1000), "retain": r["retain"]}
                for r in rows if r["broker"] in mine]

    def find_messages(user: User, since, until=None, pattern: str = "", contains: str = "", broker: str = "",
                      limit: int = 200):
        start = parse_time(since)
        end = parse_time(until, time.time())
        mine = [pick(user, broker)] if broker else readable(user)
        rows = storage.stream(start, end, pattern=pattern, contains=contains, limit=max(1, min(int(limit), 2000)))
        return [{"at": _when(r["ts"]), "broker": r["broker"], "topic": r["topic"], "value": text_of(r["payload"], 1000)}
                for r in rows if r["broker"] in mine]

    def numbers(user: User, topic: str, field: str = "", hours: float = 24, broker: str = ""):
        b = pick(user, broker)
        hours = max(0.1, min(float(hours), 24 * 400))
        width = 0 if hours <= 48 else 3600 if hours <= 24 * 31 else 6 * 3600
        until = time.time()
        rows = storage.series(b, topic, field, until - hours * 3600, until, width)
        if not rows and not storage.fields(b, topic):
            raise ToolError("no numbers stored for this topic")
        return [{"from": _when(r["ts"]), "avg": round(r["avg"], 3) if r["avg"] is not None else None,
                 "min": r["min"], "max": r["max"], "last": r["last"]} for r in rows]

    def list_devices(user: User, problems_only: bool = False, search: str = ""):
        devices = judge(build(hub, readable(user)), app.state.system.watch())
        needle = search.lower().strip()
        out = []
        for d in devices:
            if problems_only and not d.problems:
                continue
            if needle and needle not in d.name.lower() and needle not in d.model.lower():
                continue
            out.append({"name": d.name, "broker": d.broker, "kind": d.source, "model": d.model, "vendor": d.vendor,
                        "last": _when(d.ts), "online": d.online, "values": d.values,
                        "problems": [p["text"] for p in d.problems], "state_topic": d.state_topic})
        return out

    def publish(user: User, topic: str, payload: str = "", retain: bool = False, qos: int = 0, broker: str = ""):
        b = pick(user, broker)
        if b not in writable(user):
            raise ToolError("no right to send to this broker")
        try:
            app.state.connections.publish(b, topic, str(payload).encode("utf-8"), int(qos), bool(retain))
        except BrokerError as exc:
            raise ToolError(str(exc)) from exc
        return {"sent": True, "broker": b, "topic": topic}

    def clear_retained(user: User, topic: str, below: bool = False, broker: str = ""):
        b = pick(user, broker)
        if b not in writable(user):
            raise ToolError("no right to send to this broker")
        base = topic.rstrip("/")
        targets = [s.topic for s in hub.snapshot() if s.broker == b and s.retain and s.payload
                   and (s.topic == base or below and s.topic.startswith(base + "/"))]
        for t in targets:
            app.state.connections.publish(b, t, b"", 0, True)
        return {"cleared": len(targets), "topics": targets[:100]}

    def tool(fn: Callable, title: str, description: str, schema: dict, write: bool = False, destructive: bool = False) -> dict:
        return {"fn": fn, "title": title, "description": description, "schema": schema, "write": write,
                "destructive": destructive}

    return {
        "list_brokers": tool(list_brokers, "List brokers", "The brokers with connection state and number of topics.",
                             _schema({})),
        "list_devices": tool(
            list_devices, "List devices",
            "Devices recognised from Zigbee2MQTT, Frigate and the topic structure, with their values. Problems "
            "(offline, battery low, silent for much longer than usual) come first.",
            _schema({"problems_only": {"type": "boolean"}, "search": {"type": "string"}})),
        "find_topics": tool(
            find_topics, "Find topics",
            "Known topics with their last value, newest first. Filter by text (in topic or value) or by an MQTT pattern.",
            _schema({"search": {"type": "string"}, "pattern": {"type": "string", "description": "e.g. zigbee2mqtt/+/availability"},
                     "broker": _BROKER, "limit": {"type": "integer", "minimum": 1, "maximum": 500}})),
        "get_topic": tool(get_topic, "Read a topic", "Last and previous message, how often it speaks, the stored history.",
                          _schema({"topic": _TOPIC, "broker": _BROKER,
                                   "history": {"type": "integer", "minimum": 0, "maximum": 200, "description": "Default 10."}},
                                  ("topic",))),
        "messages_around": tool(
            messages_around, "Messages around a moment",
            "Everything that was said shortly before and after a moment, oldest first – to see what caused what.",
            _schema({"at": _TIME, "seconds": {"type": "integer", "description": "Before and after, default 120."},
                     "pattern": {"type": "string"}, "contains": {"type": "string"}, "broker": _BROKER,
                     "limit": {"type": "integer", "minimum": 1, "maximum": 2000}}, ("at",))),
        "find_messages": tool(
            find_messages, "Find stored messages",
            "Stored messages in a time range, newest first, filtered by topic pattern and text.",
            _schema({"since": _TIME, "until": _TIME, "pattern": {"type": "string"}, "contains": {"type": "string"},
                     "broker": _BROKER, "limit": {"type": "integer", "minimum": 1, "maximum": 2000}}, ("since",))),
        "numbers": tool(
            numbers, "Number history",
            "Averages of a numeric field of a topic over time (temperature, battery, link quality …). "
            "get_topic names the fields; empty field = the payload itself is a number.",
            _schema({"topic": _TOPIC, "field": {"type": "string"}, "hours": {"type": "number", "description": "Default 24."},
                     "broker": _BROKER}, ("topic",))),
        "publish": tool(publish, "Send a message",
                        "Publish to a topic, e.g. zigbee2mqtt/<device>/set with {\"state\":\"ON\"}. Changes the real house.",
                        _schema({"topic": _TOPIC, "payload": {"type": "string"}, "retain": {"type": "boolean"},
                                 "qos": {"type": "integer", "minimum": 0, "maximum": 2}, "broker": _BROKER}, ("topic",)),
                        write=True),
        "clear_retained": tool(clear_retained, "Delete retained messages",
                               "Make the broker forget the retained message of a topic (with below=true of a whole branch).",
                               _schema({"topic": _TOPIC, "below": {"type": "boolean"}, "broker": _BROKER}, ("topic",)),
                               write=True, destructive=True),
    }


# what a writing tool tells the open pages (see changes.py); publish nothing: what was sent comes
# back from the broker through the polling
TOOL_TOPICS: dict[str, tuple[str, ...]] = {"clear_retained": ("topics",), "publish": ()}


def mount_mcp(app: FastAPI, readable: Callable, writable: Callable) -> None:
    tools = build_tools(app, readable, writable)

    def listing(user: User) -> list[dict]:
        writer = bool(writable(user))
        return [
            {"name": name, "title": t["title"], "description": t["description"], "inputSchema": t["schema"],
             "annotations": {"title": t["title"], "readOnlyHint": not t["write"], "destructiveHint": t["destructive"],
                             "idempotentHint": False, "openWorldHint": t["write"]}}
            for name, t in tools.items() if writer or not t["write"]
        ]

    def call(user: User, name: str, arguments: dict) -> dict:
        spec = tools.get(name)
        if not spec:
            raise ValueError(f"unknown tool: {name}")
        if spec["write"] and not writable(user):
            return {"content": [_text("no write access with this key")], "isError": True}
        allowed = spec["schema"]["properties"]
        try:
            unknown = sorted(set(arguments) - set(allowed))
            if unknown:
                raise ToolError(f"unknown argument: {', '.join(unknown)}")
            missing = [key for key in spec["schema"]["required"] if arguments.get(key) in (None, "")]
            if missing:
                raise ToolError(f"missing argument: {', '.join(missing)}")
            result = spec["fn"](user, **arguments)
        except ToolError as exc:
            return {"content": [_text(str(exc))], "isError": True}
        except HTTPException as exc:
            return {"content": [_text(f"{exc.detail} (status {exc.status_code})")], "isError": True}
        except (TypeError, ValueError) as exc:
            return {"content": [_text(f"invalid arguments: {exc}")], "isError": True}
        if spec["write"] and TOOL_TOPICS.get(name):   # open pages reload (reading tools stay quiet)
            app.state.changes.notify(*TOOL_TOPICS[name])
        return {"content": [_text(result)], "isError": False}

    def answer(user: User, message: Any) -> dict | None:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
        method, params, msg_id = message["method"], message.get("params") or {}, message.get("id")
        if "id" not in message:
            return None
        try:
            if method == "initialize":
                wanted = params.get("protocolVersion")
                result = {"protocolVersion": wanted if wanted in PROTOCOLS else PROTOCOLS[0],
                          "capabilities": {"tools": {"listChanged": False}},
                          "serverInfo": {"name": "funk", "title": "Funk!", "version": __version__},
                          "instructions": INSTRUCTIONS}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": listing(user)}
            elif method == "tools/call":
                arguments = params.get("arguments") or {}
                if not isinstance(params.get("name"), str) or not isinstance(arguments, dict):
                    raise ValueError("tools/call needs a name and an arguments object")
                result = call(user, params["name"], arguments)
            else:
                return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"method not found: {method}"}}
        except ValueError as exc:
            return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32602, "message": str(exc)}}
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    @app.post("/api/mcp", tags=["mcp"])
    async def mcp(request: Request, user: User = Depends(current_user)):
        """Model Context Protocol over HTTP: JSON-RPC in, JSON out. Off until switched on under Settings → Connections."""
        if not app.state.system.mcp:
            return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {
                "code": -32000, "message": "MCP is switched off in this installation (Settings → Connections)"}}, status_code=403)
        try:
            body = json.loads(await request.body())
        except ValueError:
            return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}, status_code=400)
        if isinstance(body, list):
            answers = [a for a in (answer(user, m) for m in body) if a is not None]
            return JSONResponse(answers) if answers else Response(status_code=202)
        reply = answer(user, body)
        return JSONResponse(reply) if reply is not None else Response(status_code=202)

    @app.get("/api/mcp", tags=["mcp"], include_in_schema=False)
    @app.delete("/api/mcp", tags=["mcp"], include_in_schema=False)
    def mcp_no_stream(user: User = Depends(current_user)):
        return Response(status_code=405, headers={"Allow": "POST"})
