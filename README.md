<p align="center"><img src="docs/logo.svg" width="120" alt="Funk! logo"></p>

<h1 align="center">Funk!</h1>

<p align="center"><b>Listens to your MQTT brokers, keeps what they say and shows it as a topic tree, as devices and as a live log you can rewind.</b><br>
Self-hosted · open source (AGPL-3.0) · in English, German, French and Italian</p>

<p align="center"><i>Deutsch: <a href="README.de.md">README.de.md</a></i></p>

![A topic with its value, what changed, the chart and the last messages](docs/screenshots/en/01-topics.jpg)

*Funk* is German for “radio”.

## The idea

A desktop MQTT explorer shows what is happening right now, while it is open. Funk! runs on your server around the clock: it keeps listening, stores what was said and answers the question you usually have a day too late – *what did that sensor send last night at three?*

Funk! is the sister of [Ordnung!](https://github.com/orohde/Ordnung) (document archive) and [Wissen!](https://github.com/orohde/Wissen) (knowledge archive): same sign-in, same settings, same handling.

## What it does

- **Topics.** The tree of every topic with its last message; JSON is laid out and the fields that changed since the message before are marked. Every numeric field gets a chart (6 hours to one year) and the stored messages are listed below.
- **Devices.** Recognised from Zigbee2MQTT (`bridge/devices`), Frigate (`frigate/stats`), Tasmota (`tele/…`, `stat/…`) and the topic structure. A watchman reports devices that are offline, low on battery or unusually silent – optionally through [ntfy](https://ntfy.sh).
- **Live log with rewind.** Everything that comes in, with filters in MQTT syntax (`zigbee2mqtt/#`, `-frigate/+/stats`), only changes if you like, and a rewind to any moment that is still stored. A click on a line shows what came shortly before and after.
- **Several brokers at once.** Each with its own address, sign-in, TLS and subscriptions; all of them show side by side.
- **Rights per broker.** Per person: no access, read, or read and send. A new account – also one created by the sign-in provider – sees nothing until an administrator gives it a broker.
- **Sending.** Messages with QoS and retain, checked as JSON while you type, with templates for what you send often. Retained messages can be deleted, a single one or a whole branch.
- **Questions (optional, with AI).** “Why did the hallway light go on at 23:10?” – Funk! looks up the messages around that moment and lets an AI answer from them, in the language you chose. Providers: Claude, your own Ollama server or any other OpenAI-compatible server; off until you switch it on under *Settings → AI*.
- **Storage you can plan.** Every message word for word for a few days, numbers as 5-minute averages for a year, the last message of every topic for good. Exceptions per topic pattern, e.g. Home Assistant's own mirror only three days and only when the content changes.
- **REST API and MCP.** Everything the interface can do works over the API as well (try it under `/api/docs`). For AI assistants there is an MCP endpoint at `/api/mcp`. Keys are made under *Settings → Connections*, read-only or read and write.
- **Sign-in** with user name and password, second factor (authenticator app), sign-in through Pocket ID or any other OpenID Connect provider. Light and dark, on the phone with a bar at the bottom.
- **Your colour.** Every account picks its accent colour under *Settings → General* – lime by default, nine more to choose from, the same in all apps of the [family suite](https://worldgate.de/en/family/).

<table>
<tr><td><img src="docs/screenshots/en/02-geraete.jpg" alt="Devices, problems first"></td><td><img src="docs/screenshots/en/03-live.jpg" alt="The live log"></td></tr>
<tr><td><img src="docs/screenshots/en/04-senden.jpg" alt="Sending a message"></td><td><img src="docs/screenshots/en/06-handy.jpg" alt="On the phone" width="300"></td></tr>
</table>

## Quick start with Docker

```yaml
services:
  funk:
    image: ghcr.io/orohde/funk:latest
    container_name: funk
    restart: unless-stopped
    ports:
      - "8500:8000"
    volumes:
      - ./data:/data            # messages, settings, accounts
    environment:
      - TZ=Europe/Berlin
      # - FUNK_MQTT_URL=mqtt://user:password@broker:1883
```

```bash
docker compose up -d
```

Then open `http://localhost:8500`. The first visit creates the first administrator (only possible from the home network). Add your broker under **Settings → Broker** – or set `FUNK_MQTT_URL`, which sets up a first broker by itself as long as there is none. A user of its own for Funk! on the broker is cleanest; it needs to read `#` and, if you want to send, to write.

The image is built for `linux/amd64` and `linux/arm64` (Raspberry Pi, Apple Silicon).

### Settings

Settings are made in the app. The compose file only holds the data folder, the port and, if needed, the user:

| Variable | Default | Meaning |
|---|---|---|
| `PUID` / `PGID` / `UMASK` | `99` / `100` / `0002` | User, group and umask the app runs as when the container starts as root (no effect with `--user`) |
| `TZ` | `UTC` | Time zone, e.g. `Europe/Berlin` |
| `VERSIONSPRUEFUNG` | on | `0` switches the daily check for new versions off for good (see below) |
| `FUNK_TRUSTED_PROXIES` | private ranges | Which addresses may report the client address via `X-Forwarded-For`, comma-separated. Best set to your reverse proxy's address |

These variables only preset a fresh installation; once something is saved in the app, the app counts:

| Variable | in the app under |
|---|---|
| `FUNK_ADMIN_USER` / `FUNK_ADMIN_PASSWORD` | Setup page on the first visit (the variables create the account only while there is none) |
| `FUNK_MQTT_URL` | *Settings → Broker* (taken over once) |
| `FUNK_API_TOKEN` | *Settings → Connections* (taken over once) |
| `FUNK_INTERNAL_NETWORKS` | *Settings → Security → Home network* |
| `FUNK_OIDC_ISSUER`, `FUNK_OIDC_CLIENT_ID`, `FUNK_OIDC_CLIENT_SECRET` | *Settings → Security → Sign-in through Pocket ID* |

### New versions

Once a day Funk! asks `version.worldgate.de` whether there is a new version. If there is, administrators see a button at the top with instructions for updating. Only the name of the app, the installed version and the kind of installation (e.g. Docker) are sent – no identifier, no messages, no names. Only daily totals are stored there, no IP addresses. Switch it off under *Settings → About*, or for good with `VERSIONSPRUEFUNG=0`.

### Signing in from outside

**Sign-in through Pocket ID (or any OpenID Connect provider):** under *Settings → Security* enter the provider address, client ID and secret, and register the callback address shown there (`https://<host>/api/oidc/callback`) at the provider. An account with the same user name is linked; an administrator's, or one linked to another provider before, only after its password has been entered here. Unknown people get a plain account without brokers, or none if you turn that off. User name and password always keep working, so you still get in when the provider is down.

Funk! can tell whether a sign-in comes from the home network or from outside, also behind a reverse proxy. Under *Settings → Security* access from outside can be limited to accounts with a second factor. Since Funk! can switch things in your house, think twice before you open it to the internet at all – a VPN is the calmer way.

### For AI assistants (MCP)

MCP access is off in a fresh installation; an administrator switches it on under *Settings → Connections*. The endpoint `/api/mcp` speaks the Model Context Protocol (streamable HTTP) and takes the same key as the REST API as `Authorization: Bearer <key>`. The tools: list brokers and devices, find topics, read a topic with its history, messages around a moment, search messages, number series, and – with a writing key – send and delete retained messages.

## How things are stored

```
data/
  raw/2026-12-16.db     every message word for word, one SQLite file per day (14 days by default)
  series.db             numbers as 5-minute averages (one year by default)
  state.db              the last message of every topic
  brokers.json          brokers (passwords stay on the server and are never sent to the page)
  users.json, …         accounts, sessions, settings
```

A broker sends all retained messages at once when a client subscribes; Mosquitto drops what does not fit into its queue for the client. Funk! therefore fetches them again, branch by branch, in small portions right after connecting.

## Development

```bash
python -m venv .venv && .venv/bin/pip install ./pakete/*.whl -e '.[dev]'
.venv/bin/python -m pytest -q
FUNK_DATA=./data FUNK_ADMIN_PASSWORD=test-password-1 FUNK_PORT=8500 .venv/bin/python -m funk
```

`tools/demo/demo_feed.py` fills an empty broker with an invented house (Zigbee devices, a camera, a Tasmota plug; `--en` for English names) – handy for trying things out; `tools/demo/screenshots.py` takes the pictures above.

What the app shares with its sister apps (accounts, sign-in, API keys, settings) comes as the package [Fundament](https://github.com/orohde/Fundament), which lies in `pakete/`.

Python · FastAPI · paho-mqtt · SQLite · SAP Fundamental Styles. The interface needs no build step.

## Licence

[GNU Affero General Public License v3.0](LICENSE). Free software, no paid edition. More at [worldgate.de](https://worldgate.de).
