<p align="center"><img src="docs/logo.svg" width="120" alt="Funk!-Logo"></p>

<h1 align="center">Funk!</h1>

<p align="center"><b>Hört bei deinen MQTT-Brokern mit, hebt auf, was dort gesagt wird, und zeigt es als Topic-Baum, als Geräte und als Logbuch zum Zurückspulen.</b><br>
Selbst gehostet · Open Source (AGPL-3.0) · auf Deutsch, Englisch, Französisch und Italienisch</p>

<p align="center"><i>English: <a href="README.md">README.md</a></i></p>

![Ein Topic mit Wert, Änderung, Verlauf und letzten Nachrichten](docs/screenshots/de/01-topics.jpg)

## Die Idee

Ein MQTT-Explorer auf dem Rechner zeigt, was gerade passiert – solange er offen ist. Funk! läuft rund um die Uhr auf deinem Server: Es hört weiter zu, hebt auf, was gesagt wurde, und beantwortet die Frage, die man meist einen Tag zu spät hat: *Was hat der Sensor heute Nacht um drei geschickt?*

Funk! ist die Schwester von [Ordnung!](https://github.com/orohde/Ordnung) (Dokumentenarchiv) und [Wissen!](https://github.com/orohde/Wissen) (Wissensarchiv): gleiche Anmeldung, gleiche Einstellungen, gleiche Bedienung.

## Was es kann

- **Topics.** Der Baum aller Topics mit der letzten Nachricht; JSON wird aufbereitet, die Felder, die sich seit der Nachricht davor geändert haben, sind markiert. Jedes Zahlenfeld bekommt einen Verlauf (6 Stunden bis ein Jahr), darunter stehen die gespeicherten Nachrichten.
- **Geräte.** Erkannt aus Zigbee2MQTT (`bridge/devices`), Frigate (`frigate/stats`), Tasmota (`tele/…`, `stat/…`) und dem Aufbau der Topics. Ein Wächter meldet Geräte, die offline sind, wenig Akku haben oder ungewöhnlich still sind – auf Wunsch per [ntfy](https://ntfy.sh).
- **Logbuch zum Zurückspulen.** Alles, was hereinkommt, mit Filtern in MQTT-Schreibweise (`zigbee2mqtt/#`, `-frigate/+/stats`), auf Wunsch nur Änderungen, und zurückspulen zu jedem Zeitpunkt, der noch gespeichert ist. Ein Klick auf eine Zeile zeigt, was kurz davor und danach kam.
- **Mehrere Broker gleichzeitig.** Jeder mit eigener Adresse, Anmeldung, TLS und eigenen Abos; alle erscheinen nebeneinander.
- **Rechte je Broker.** Je Person: kein Zugriff, lesen oder lesen und senden. Ein neues Konto – auch eins, das der Anmeldedienst anlegt – sieht nichts, bis ein Administrator ihm einen Broker gibt.
- **Senden.** Nachrichten mit QoS und Retain, beim Tippen als JSON geprüft, mit Vorlagen für Häufiges. Retained-Nachrichten lassen sich löschen, einzeln oder ein ganzer Zweig.
- **Fragen (optional, mit KI).** „Warum ging um 23:10 das Flurlicht an?“ – Funk! sucht die Nachrichten um diesen Zeitpunkt heraus und lässt eine KI daraus antworten. Anbieter: Claude, ein eigener Ollama-Server oder ein anderer OpenAI-kompatibler Server; aus, bis du es unter *Einstellungen → KI* einschaltest.
- **Planbarer Speicher.** Jede Nachricht ein paar Tage im Wortlaut, Zahlen als 5-Minuten-Mittel ein Jahr lang, die letzte Nachricht jedes Topics dauerhaft. Ausnahmen je Topic-Muster, z. B. der Spiegel von Home Assistant nur drei Tage und nur bei geändertem Inhalt.
- **REST-API und MCP.** Alles, was die Oberfläche kann, geht auch über die API (ausprobieren unter `/api/docs`). Für KI-Assistenten gibt es einen MCP-Endpunkt unter `/api/mcp`. Schlüssel entstehen unter *Einstellungen → Verbindungen*, nur lesen oder lesen und schreiben.
- **Anmeldung** mit Benutzer und Passwort, zweitem Faktor (Authenticator-App), Anmeldung über Pocket ID oder einen anderen OpenID-Connect-Anbieter. Hell und dunkel, auf dem Handy mit Leiste unten.
- **Deine Farbe.** Jedes Konto wählt seine Akzentfarbe unter *Einstellungen → Allgemein* – Limette als Vorgabe, neun weitere zur Wahl, gleich in allen Programmen der [Familien-Suite](https://worldgate.de/familie/).

<table>
<tr><td><img src="docs/screenshots/de/02-geraete.jpg" alt="Geräte, Auffälliges zuerst"></td><td><img src="docs/screenshots/de/03-live.jpg" alt="Das Logbuch"></td></tr>
<tr><td><img src="docs/screenshots/de/04-senden.jpg" alt="Eine Nachricht senden"></td><td><img src="docs/screenshots/de/06-handy.jpg" alt="Auf dem Handy" width="300"></td></tr>
</table>

## Schnellstart mit Docker

```yaml
services:
  funk:
    image: ghcr.io/orohde/funk:latest
    container_name: funk
    restart: unless-stopped
    ports:
      - "8500:8000"
    volumes:
      - ./data:/data            # Nachrichten, Einstellungen, Konten
    environment:
      - TZ=Europe/Berlin
      # - FUNK_MQTT_URL=mqtt://benutzer:passwort@broker:1883
```

```bash
docker compose up -d
```

Dann `http://localhost:8500` öffnen. Der erste Besuch legt den ersten Administrator an (nur aus dem Heimnetz möglich). Den Broker trägst du unter **Einstellungen → Broker** ein – oder setzt `FUNK_MQTT_URL`, dann richtet Funk! einen ersten Broker selbst ein, solange es keinen gibt. Am saubersten ist ein eigener MQTT-Benutzer für Funk!; er braucht Leserecht auf `#` und, wenn du senden willst, Schreibrecht.

Das Image gibt es für `linux/amd64` und `linux/arm64` (Raspberry Pi, Apple Silicon).

### Einstellungen

Eingestellt wird in der App. In die Compose-Datei gehören nur Datenordner, Port und bei Bedarf der Benutzer:

| Variable | Vorgabe | Bedeutung |
|---|---|---|
| `PUID` / `PGID` / `UMASK` | `99` / `100` / `0002` | Benutzer, Gruppe und umask, wenn der Container als root startet (ohne Wirkung mit `--user`) |
| `TZ` | `UTC` | Zeitzone, z. B. `Europe/Berlin` |
| `VERSIONSPRUEFUNG` | an | `0` schaltet die tägliche Suche nach neuen Versionen dauerhaft ab (siehe unten) |
| `FUNK_TRUSTED_PROXIES` | private Bereiche | Welche Adressen die Client-Adresse per `X-Forwarded-For` melden dürfen, durch Kommas getrennt. Am besten die Adresse deines Reverse Proxys |

Diese Variablen belegen nur eine frische Installation vor; sobald in der App etwas gespeichert ist, gilt die App:

| Variable | in der App unter |
|---|---|
| `FUNK_ADMIN_USER` / `FUNK_ADMIN_PASSWORD` | Einrichtungsseite beim ersten Besuch (die Variablen legen das Konto nur an, solange es keins gibt) |
| `FUNK_MQTT_URL` | *Einstellungen → Broker* (einmal übernommen) |
| `FUNK_API_TOKEN` | *Einstellungen → Verbindungen* (einmal übernommen) |
| `FUNK_INTERNAL_NETWORKS` | *Einstellungen → Sicherheit → Heimnetz* |
| `FUNK_OIDC_ISSUER`, `FUNK_OIDC_CLIENT_ID`, `FUNK_OIDC_CLIENT_SECRET` | *Einstellungen → Sicherheit → Anmeldung über Pocket ID* |

### Neue Versionen

Einmal am Tag fragt Funk! bei `version.worldgate.de`, ob es eine neue Version gibt. Wenn ja, sehen Administratoren oben einen Knopf mit einer Anleitung zum Aktualisieren. Übertragen werden nur der Name der App, die installierte Version und die Installationsart (z. B. Docker) – keine Kennung, keine Nachrichten, keine Namen. Dort werden nur Tagessummen gespeichert, keine IP-Adressen. Abschalten unter *Einstellungen → Über* oder dauerhaft mit `VERSIONSPRUEFUNG=0`.

### Anmelden von außen

**Anmeldung über Pocket ID (oder einen anderen OpenID-Connect-Anbieter):** Unter *Einstellungen → Sicherheit* Anbieter-Adresse, Client-ID und Geheimnis eintragen und die dort angezeigte Rücksprungadresse (`https://<host>/api/oidc/callback`) beim Anbieter hinterlegen. Ein Konto mit gleichem Benutzernamen wird verknüpft, das eines Administrators oder eines schon anderswo verknüpften erst, nachdem hier dessen Passwort eingegeben wurde. Unbekannte bekommen ein einfaches Konto ohne Broker, oder gar keins, wenn du das abschaltest. Benutzer und Passwort funktionieren immer weiter – so kommst du auch hinein, wenn der Anbieter ausfällt.

Funk! erkennt, ob eine Anmeldung aus dem Heimnetz oder von außen kommt, auch hinter einem Reverse Proxy. Unter *Einstellungen → Sicherheit* lässt sich der Zugang von außen auf Konten mit zweitem Faktor beschränken. Weil Funk! in deinem Haus schalten kann, überleg gut, ob du es überhaupt ins Internet stellst – ein VPN ist der ruhigere Weg.

### Für KI-Assistenten (MCP)

In einer frischen Installation ist MCP aus; ein Administrator schaltet es unter *Einstellungen → Verbindungen* ein. Der Endpunkt `/api/mcp` spricht das Model Context Protocol (Streamable HTTP) und nimmt denselben Schlüssel wie die REST-API als `Authorization: Bearer <Schlüssel>`. Die Werkzeuge: Broker und Geräte auflisten, Topics finden, ein Topic mit Verlauf lesen, Nachrichten um einen Zeitpunkt, Nachrichten suchen, Zahlenreihen und – mit schreibendem Schlüssel – senden und Retained-Nachrichten löschen.

## Wie gespeichert wird

```
data/
  raw/2026-12-16.db     jede Nachricht im Wortlaut, eine SQLite-Datei je Tag (Vorgabe 14 Tage)
  series.db             Zahlen als 5-Minuten-Mittel (Vorgabe ein Jahr)
  state.db              die letzte Nachricht jedes Topics
  brokers.json          Broker (Passwörter bleiben auf dem Server und gehen nie an die Seite)
  users.json, …         Konten, Sitzungen, Einstellungen
```

Beim Abonnieren schickt ein Broker alle Retained-Nachrichten auf einmal; Mosquitto verwirft, was nicht in seine Warteschlange für den Client passt. Funk! holt sie deshalb direkt nach dem Verbinden Ast für Ast in kleinen Portionen nach.

## Entwicklung

```bash
python -m venv .venv && .venv/bin/pip install ./pakete/*.whl -e '.[dev]'
.venv/bin/python -m pytest -q
FUNK_DATA=./data FUNK_ADMIN_PASSWORD=test-password-1 FUNK_PORT=8500 .venv/bin/python -m funk
```

`tools/demo/demo_feed.py` füllt einen leeren Broker mit einem erfundenen Haus (Zigbee-Geräte, eine Kamera, eine Tasmota-Steckdose; `--en` für englische Namen) – praktisch zum Ausprobieren; `tools/demo/screenshots.py` nimmt die Bilder oben auf.

Was die App mit ihren Schwestern gemeinsam hat (Konten, Anmeldung, API-Schlüssel, Einstellungen), kommt als Paket [Fundament](https://github.com/orohde/Fundament) und liegt in `pakete/`.

Python · FastAPI · paho-mqtt · SQLite · SAP Fundamental Styles. Die Oberfläche braucht keinen Build-Schritt.

## Lizenz

[GNU Affero General Public License v3.0](LICENSE). Freie Software, keine Bezahlversion. Mehr auf [worldgate.de](https://worldgate.de).
