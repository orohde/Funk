/* Funk! – web UI (vanilla JS, Fundamental Styles) */
'use strict';

// ------------------------------------------------------------------ i18n

const I18N = {
  de: {
    "api.keys": "API-Schlüssel",
    "api.keys.hint": "Jedes Programm bekommt seinen eigenen Schlüssel, dann lässt sich einer allein widerrufen. „Lesen und schreiben“ öffnet alles wie ein Administrator, „Nur lesen“ zeigt alle Broker, sendet aber nichts.",
    "api.col.name": "Name",
    "api.col.right": "Recht",
    "api.col.made": "Angelegt",
    "api.col.last": "Zuletzt benutzt",
    "api.none2": "Noch kein Schlüssel. Die API geht dann nur mit angemeldetem Browser.",
    "api.name.ph": "Name, z. B. Claude oder Home Assistant",
    "api.right.write": "Lesen und schreiben",
    "api.right.read": "Nur lesen",
    "api.add": "Schlüssel anlegen",
    "api.fresh": "Das ist der neue Schlüssel. Jetzt kopieren – er wird nur einmal gezeigt.",
    "api.never": "noch nie",
    "api.renew": "Neu erzeugen",
    "api.renew.q": "Neuen Schlüssel für „{name}“ erzeugen? Der bisherige gilt sofort nicht mehr.",
    "api.del.q2": "Schlüssel „{name}“ löschen? Programme, die ihn benutzen, kommen dann nicht mehr hinein.",
    "api.saved": "„{name}“ gespeichert.",
    "err.a key with this name exists": "Einen Schlüssel mit diesem Namen gibt es schon.",
    "err.name must have 1 to 60 characters": "Der Name braucht 1 bis 60 Zeichen.",
    "login.user": "Benutzer",
    "login.pass": "Passwort",
    "login.submit": "Anmelden",
    "login.error": "Anmeldung fehlgeschlagen.",
    "app.logout": "Abmelden",
    "home.tip": "Zur Startseite",
    "pv.bottom": "Lesebereich unten anzeigen",
    "pv.right": "Lesebereich rechts anzeigen",
    "pv.lay.bottom": "Unten",
    "pv.lay.right": "Rechts",
    "st.trash": "Papierkorb",
    "st.trash.days": "Endgültig löschen nach",
    "st.trash.unit": "Tagen",
    "st.trash.hint": "Gelöschte Dokumente liegen im Papierkorb (.papierkorb im Archiv). Nach dieser Frist löscht Funk! sie einmal am Tag endgültig. 0 heißt: nie.",
    "acc.lang": "Sprache",
    "acc.lang.hint": "Gilt für dieses Konto auf allen Geräten.",
    "set.general": "Allgemein",
    "set.connections": "Verbindungen",
    "set.about": "Über",
    "gen.theme": "Farbschema",
    "gen.theme.system": "Auto (wie das System)",
    "gen.theme.light": "Hell",
    "gen.theme.dark": "Dunkel",
    "gen.theme.hint": "Gilt für diesen Browser. Der Knopf oben in der Leiste schaltet ebenfalls um.",
    "gen.accent": "Farbe",
    "gen.accent.hint": "Die Farbe der Leiste und der Auswahl. Gilt für dieses Konto auf allen Geräten.",
    "gen.accent.std": "Standard der App",
    "accent.sonne": "Sonnengelb",
    "accent.mandarine": "Mandarine",
    "accent.koralle": "Koralle",
    "accent.lagune": "Lagune",
    "accent.himmel": "Himmelblau",
    "accent.lavendel": "Lavendel",
    "accent.limette": "Limette",
    "accent.salbei": "Salbei",
    "accent.sand": "Sand",
    "accent.schiefer": "Schiefer",
    "acc.pw": "Passwort",
    "acc.new.hint": "Mindestlänge: {min} Zeichen. Andere Geräte werden danach abgemeldet.",
    "st.archive.q": "Archivordner auf {path} umstellen? Funk! liest danach diesen Ordner ein.",
    "usr.resettotp.label": "Zweiten Faktor zurücksetzen",
    "usr.resettotp.hint": "Wenn das Telefon verloren ist. Das Konto richtet ihn danach neu ein.",
    "sec.nets.label": "Adressbereiche",
    "tree.expand": "Alle aufklappen",
    "tree.collapse": "Alle zuklappen",
    "err.folder exists": "Diesen Ordner gibt es dort schon.",
    "err.folder not found": "Den Ordner gibt es nicht mehr.",
    "err.folder not empty": "Im Ordner liegen noch Dokumente.",
    "err.folder name missing": "Bitte einen Namen für den Ordner eingeben.",
    "err.a folder cannot go into itself": "Ein Ordner kann nicht in sich selbst verschoben werden.",
    "set.title": "Einstellungen",
    "set.account": "Mein Konto",
    "set.users": "Benutzer",
    "set.system": "System",
    "set.ai": "KI",
    "set.back": "← Zurück",
    "set.storage": "Ablage",
    "st.intro": "Wo das Archiv liegt, wie lange der Papierkorb aufbewahrt und wie die Bereiche heißen. Für den Archivordner stehen die Ordner zur Auswahl, die dem Container zur Verfügung stehen.",
    "st.area.new": "Neuer Bereich",
    "st.area.name.ph": "Kurzname, z. B. haus",
    "st.area.label.ph": "Anzeigename, z. B. Haus Musterweg",
    "st.area.add": "Bereich anlegen",
    "st.area.hint2": "Ein Bereich ist ein Hauptordner im Archiv und muss keinem Konto gehören. Wer ihn sehen oder befüllen darf, legst du danach unter Benutzer fest.",
    "st.area.added": "Bereich „{name}“ angelegt. Rechte vergibst du unter Einstellungen → Benutzer.",
    "st.area.del": "Leeren Bereich entfernen",
    "st.area.del.q": "Leeren Bereich „{name}“ entfernen?",
    "err.invalid area name": "Kurzname: Kleinbuchstaben, Ziffern, Punkt, Binde- oder Unterstrich.",
    "err.area exists": "Diesen Bereich gibt es schon.",
    "err.area contains documents": "In diesem Bereich liegen Dokumente, er lässt sich nicht entfernen.",
    "err.Vikunja is not set up": "Vikunja ist noch nicht eingerichtet (Einstellungen → Verbindungen).",
    "err.no Vikunja project chosen": "In den Einstellungen ist noch kein Vikunja-Projekt gewählt.",
    "err.Vikunja refused the token": "Vikunja lehnt den Token ab – abgelaufen oder ohne die nötigen Rechte?",
    "err.Vikunja cannot be reached": "Vikunja ist nicht erreichbar.",
    "err.address must start with https://": "Die Adresse muss mit https:// beginnen.",
    "err.only for PDFs": "Das geht nur bei PDFs.",
    "err.the text of this PDF is not read yet": "Der Text dieser PDF ist noch nicht gelesen – bitte gleich noch einmal versuchen.",
    "err.the text of this document is not read yet": "Der Text dieses Dokuments ist noch nicht gelesen – bitte gleich noch einmal versuchen.",
    "err.this area is never sent to the AI": "Dieser Bereich geht nie an die KI (Einstellungen → KI).",
    "err.only links": "Nur Links sind erlaubt.",
    "err.unknown item": "Diese Datei liegt nicht mehr im Eingang.",
    "err.locked": "Wird gerade von {by} bearbeitet.",
    "err.lock required": "Die Bearbeitungssperre fehlt. Bitte „Bearbeiten“ erneut wählen.",
    "err.page changed meanwhile": "Die Seite wurde inzwischen an anderer Stelle geändert. Kopiere deinen Text, lade die Seite neu und füge ihn wieder ein.",
    "err.target exists": "Am Ziel liegt schon eine Datei mit diesem Namen.",
    "err.already in this folder": "Das Dokument liegt schon in diesem Ordner.",
    "err.nothing changed": "Es hat sich nichts geändert.",
    "err.no write access": "Dafür fehlt das Schreibrecht.",
    "err.archive is read-only": "Das Archiv ist nur lesend eingehängt – Ordner mit Dokumenten lassen sich erst nach dem Import umbenennen.",
    "err.invalid folder name": "Ungültiger Ordnername: {name}",
    "err.file too large": "Die Datei ist zu groß (höchstens 50 MB).",
    "err.file not found": "Die Datei wurde nicht gefunden.",
    "err.too many pins": "Mehr als 200 Dokumente lassen sich nicht anpinnen.",
    "err.unknown area": "Bitte einen Bereich wählen.",
    "err.the area is not empty": "In diesem Bereich liegen noch Links. Bitte erst verschieben oder löschen.",
    "err.the last area cannot be removed": "Der letzte Bereich bleibt.",
    "err.cannot delete": "Die Datei ließ sich nicht löschen (Eingangsordner schreibgeschützt?).",
    "err.title missing": "Bitte einen Titel eingeben.",
    "err.AI is disabled": "KI ist in den Einstellungen nicht eingeschaltet.",
    "st.areas": "Bereiche",
    "st.areas.hint": "Anzeigename je Bereich. Leer lassen = Anzeigename des gleichnamigen Kontos bzw. der Ordnername.",
    "st.archive": "Archivordner",
    "st.path": "Pfad",
    "st.browse": "Durchsuchen",
    "st.ok.rw": "vorhanden · lesbar · beschreibbar",
    "st.ok.ro": "vorhanden · nur lesbar",
    "st.missing": "nicht vorhanden oder nicht lesbar",
    "st.files": "{n} Dateien darin",
    "st.saved": "Gespeichert.",
    "st.choose": "Diesen Ordner wählen",
    "st.up": "eine Ebene höher",
    "st.roots": "Verfügbare Ordner",
    "st.nodirs": "keine Unterordner",
    "err.archive folder not readable": "Der Archivordner ist nicht vorhanden oder nicht lesbar.",
    "err.absolute path required": "Bitte einen vollständigen Pfad angeben (beginnt mit /).",
    "ai.clearkey": "Entfernen",
    "err.no API key": "Es ist kein API-Schlüssel hinterlegt.",
    "err.API key rejected": "Der API-Schlüssel wurde abgelehnt.",
    "err.monthly limit reached": "Das Monatslimit ist erreicht.",
    "err.no server address": "Es fehlt die Server-Adresse.",
    "err.cannot reach the Anthropic API": "Die Anthropic-API ist nicht erreichbar.",
    "err.unknown model": "Das Modell „{model}“ kennt der Anbieter nicht.",
    "err.not an Anthropic key": "Das ist kein Anthropic-Schlüssel (er beginnt mit sk-ant-). Hat ein Passwortmanager das Feld gefüllt?",
    "acc.who": "Angemeldet als {name}",
    "acc.old": "Aktuelles Passwort",
    "acc.new": "Neues Passwort",
    "acc.change": "Passwort ändern",
    "acc.ok": "Passwort geändert.",
    "login.code": "Code aus der App",
    "login.code.hint": "Oder einer deiner Wiederherstellungscodes.",
    "login.need.code": "Bitte den Code aus deiner Authenticator-App eingeben.",
    "login.bad.code": "Der Code stimmt nicht oder wurde schon benutzt.",
    "login.locked": "Zu viele Fehlversuche. Bitte in {s} Sekunden noch einmal versuchen.",
    "login.need.2fa": "Von außen geht die Anmeldung nur mit zweitem Faktor. Richte ihn im Heimnetz unter Einstellungen → Mein Konto ein.",
    "acc.ok.out": "Passwort geändert. {n} andere Geräte wurden abgemeldet.",
    "mfa.title": "Zweiter Faktor",
    "mfa.state.on": "Eingeschaltet. Von außen fragt Funk! nach dem Code aus der App. Noch {n} Wiederherstellungscodes übrig.",
    "mfa.state.off": "Nicht eingerichtet. Mit einem zweiten Faktor reicht ein gestohlenes Passwort nicht mehr, um von außen hineinzukommen.",
    "mfa.setup": "Einrichten",
    "mfa.scan": "Scanne den Code mit einer Authenticator-App (zum Beispiel Bitwarden, 2FAS, Aegis oder Google Authenticator) und gib dann die sechs Ziffern ein, die sie anzeigt.",
    "mfa.manual": "Oder von Hand eingeben:",
    "mfa.confirm": "Einschalten",
    "mfa.codes.hint": "Deine Wiederherstellungscodes. Mit jedem kommst du einmal hinein, falls das Telefon weg ist. Lege sie jetzt sicher ab, zum Beispiel im Passwortmanager. Funk! zeigt sie nicht noch einmal.",
    "mfa.copy": "Kopieren",
    "mfa.copied": "Kopiert.",
    "mfa.done": "Ich habe sie gesichert",
    "mfa.renew": "Neue Wiederherstellungscodes",
    "mfa.off": "Zweiten Faktor ausschalten",
    "mfa.code.or": "Code oder Wiederherstellungscode",
    "mfa.off.btn": "Ausschalten",
    "mfa.off.q": "Zweiten Faktor wirklich ausschalten? Von außen reicht dann wieder das Passwort.",
    "mfa.off.ok": "Der zweite Faktor ist aus.",
    "ses.title": "Angemeldete Geräte",
    "ses.others": "Alle anderen abmelden",
    "ses.this": "dieses Gerät",
    "ses.out": "von außen",
    "ses.in": "Heimnetz",
    "ses.mfa": "mit Code",
    "ses.seen": "zuletzt {time}",
    "ses.since": "angemeldet {time}",
    "ses.end": "Abmelden",
    "ses.ended": "{n} Geräte abgemeldet.",
    "usr.mfa": "Zweiter Faktor",
    "usr.mfa.on": "an",
    "usr.mfa.off": "aus",
    "usr.signout": "Auf allen Geräten abmelden",
    "usr.resettotp": "Zweiten Faktor zurücksetzen (wenn das Telefon verloren ist)",
    "set.security": "Sicherheit",
    "setup.intro": "Willkommen! Noch gibt es kein Konto. Lege jetzt den ersten Administrator an – weitere Konten folgen später unter Einstellungen → Benutzer.",
    "setup.name": "Anzeigename",
    "setup.pass2": "Passwort wiederholen",
    "setup.hint": "Mindestens 8 Zeichen. Ist die App aus dem Internet erreichbar, nimm lieber ein längeres und richte danach unter Mein Konto den zweiten Faktor ein.",
    "setup.submit": "Konto anlegen",
    "setup.mismatch": "Die beiden Passwörter sind nicht gleich.",
    "setup.short": "Das Passwort ist zu kurz (mindestens {min} Zeichen).",
    "setup.badname": "Benutzername: nur Kleinbuchstaben, Ziffern, Punkt, Binde- und Unterstrich.",
    "setup.outside": "Die Ersteinrichtung geht nur aus dem Heimnetz. Öffne Funk! zu Hause oder über das VPN.",
    "setup.done": "Es gibt schon ein Konto – bitte anmelden.",
    "sys.work": "Hintergrundarbeit",
    "sys.f.ocr": "Texterkennung für Scans",
    "sys.f.ocr.hint": "Liest Text aus gescannten Seiten, damit die Suche sie findet. Aus: nur Dokumente mit eingebettetem Text werden durchsuchbar.",
    "sys.f.lang": "Sprachen",
    "sys.f.pages": "Höchstens Seiten je Dokument",
    "sys.f.rescan": "Neu einlesen alle (Min.)",
    "sys.f.workers": "Dokumente gleichzeitig lesen",
    "sys.f.hint": "Änderungen gelten sofort, ohne Neustart. Schon gelesene Dokumente werden nicht noch einmal gelesen.",
    "sys.f.defaults": "Standardwerte",
    "sys.f.langs": "Installiert: {list}. Mehrere mit + verbinden, z. B. deu+eng.",
    "sys.f.nolangs": "Tesseract ist nicht installiert, Texterkennung ist nicht möglich.",
    "sys.f.cpus": "Der Rechner hat {n} Kerne. Mehr gleichzeitig ist schneller, belastet den Server aber stärker.",
    "sec.nets": "Heimnetz",
    "sec.nets.hint": "Adressbereiche, die als „zu Hause“ gelten (LAN, VPN). Alles andere ist „von außen“. Leer lassen für die Vorgabe.",
    "sec.nets.here": "Deine Adresse gerade: {ip} ({where}).",
    "sec.nets.in": "zählt als Heimnetz",
    "sec.nets.out": "zählt als außen",
    "err.own address": "Deine eigene Adresse {ip} zählte dann nicht mehr als Heimnetz. Nimm ihren Bereich mit auf.",
    "err.not a network": "„{net}“ ist kein Adressbereich (Beispiel: 192.168.1.0/24).",
    "err.range": "Bitte eine Zahl von {low} bis {high}.",
    "err.languages like deu+eng": "Sprachen bitte wie deu+eng angeben.",
    "set.api": "API",
    "api.intro": "Alles, was die Oberfläche kann, geht auch per REST-API unter /api/, für Skripte, Kurzbefehle oder Home Assistant.",
    "api.copy": "Kopieren",
    "api.del": "Löschen",
    "api.copied": "Schlüssel kopiert",
    "api.ref": "Beschreibung aller Endpunkte",
    "api.ref.hint": "Funk! beschreibt seine API selbst: jeder Endpunkt mit Parametern und Antwort, direkt im Browser ausprobierbar (mit deiner Anmeldung).",
    "api.open": "API-Beschreibung öffnen",
    "api.guide": "Anleitung mit Beispielen",
    "sec.policy": "Anmeldung",
    "sec.ext": "Von außen nur mit zweitem Faktor",
    "sec.ext.hint": "Konten ohne zweiten Faktor können sich dann nur noch im Heimnetz anmelden. Einschalten lässt sich das erst, wenn dein eigenes Konto einen hat.",
    "sec.int": "Zweiten Faktor auch im Heimnetz verlangen",
    "sec.int.hint": "Sonst reicht zu Hause das Passwort. Von außen fragt Funk! immer nach dem Code, wenn ein Konto einen zweiten Faktor hat.",
    "sec.min": "Mindestlänge für Passwörter",
    "sec.min.hint": "Gilt für neue Passwörter, bestehende bleiben gültig. Ist Funk! aus dem Internet erreichbar, sind lange Passwörter und ein zweiter Faktor ratsam.",
    "sec.without": "Noch ohne zweiten Faktor: {names}. Diese Konten kommen dann nur noch im Heimnetz hinein.",
    "sec.ntfy": "Benachrichtigungen per ntfy",
    "sec.url": "Topic-Adresse",
    "sec.token": "Zugangs-Token",
    "sec.token.set": "gespeichert – leer lassen = unverändert",
    "login.or": "oder",
    "login.oidc": "Mit {name} anmelden",
    "login.oidc.unreachable": "{name} antwortet gerade nicht. Melde dich bitte hier mit Benutzer und Passwort an.",
    "login.oidc.noaccount": "Für dich gibt es hier noch kein Konto. Bitte wende dich an den Admin.",
    "login.oidc.denied": "Die Anmeldung bei {name} wurde abgebrochen.",
    "login.oidc.expired": "Die Anmeldung hat zu lange gedauert. Bitte noch einmal versuchen.",
    "login.oidc.failed": "Die Anmeldung über {name} hat nicht geklappt. Bitte noch einmal versuchen.",
    "login.oidc.confirm": "Damit {name} mit deinem Konto verknüpft wird, melde dich bitte einmal mit Benutzer und Passwort an. Der Rest geht von allein.",
    "login.oidc.nopassword": "Bei {name} hat es geklappt, aber dein Konto hier gehört noch nicht dazu und hat kein Passwort. Bitte lass dir vom Admin eines geben und versuche es dann noch einmal.",
    "err.damaged file": "Eine Datei der App ist beschädigt. Sie wurde nicht verändert, Einzelheiten stehen im Protokoll.",
    "err.an administrator needs a password before the provider changes": "Bitte gib zuerst einem Administrator ein Passwort. Sonst käme nach dem Wechsel des Anbieters niemand mehr hinein.",
    "err.monthly limit must be 0 or more": "Das Monatslimit darf nicht negativ sein. 0 heißt: ohne Limit.",
    "err.server address must start with http:// or https://": "Die Server-Adresse muss mit http:// oder https:// beginnen.",
    "err.API key belongs to another provider or address": "Der API-Schlüssel gehört zu einem anderen Anbieter oder einer anderen Adresse. Bitte trag ihn für diesen Anbieter noch einmal ein.",
    "err.field": "Das Feld „{field}“ wird so nicht angenommen: {why}",
    "oidc.title": "Anmeldung über Pocket ID",
    "oidc.intro": "Statt Benutzer und Passwort meldet man sich mit dem Passkey bei Pocket ID (oder einem anderen OpenID-Connect-Anbieter) an. Benutzer und Passwort bleiben immer möglich – so kommt man auch hinein, wenn der Anbieter einmal ausfällt.",
    "oidc.on": "Einschalten",
    "oidc.on.hint": "Die Anmeldeseite zeigt dann einen zweiten Knopf.",
    "oidc.issuer": "Adresse des Anbieters",
    "oidc.client": "Client-ID",
    "oidc.secret": "Client-Secret",
    "oidc.callback": "Rücksprungadresse",
    "oidc.copy": "Kopieren",
    "oidc.copied": "Kopiert.",
    "oidc.callback.hint": "So beim Anbieter eintragen (in Pocket ID: Callback-URL des Clients).",
    "oidc.name": "Text auf dem Knopf",
    "oidc.name.hint": "„Mit … anmelden“.",
    "oidc.create": "Neue Konten anlegen",
    "oidc.create.hint": "Wer sich zum ersten Mal über den Anbieter anmeldet, bekommt ein einfaches Konto ohne Administratorrechte. Ein Konto mit gleichem Benutzernamen wird verknüpft. Aus: nur vorhandene Konten.",
    "oidc.linked": "Verknüpft: {names}",
    "oidc.linked.none": "Noch kein Konto verknüpft – das passiert bei der ersten Anmeldung über den Anbieter.",
    "oidc.test": "Verbindung prüfen",
    "oidc.test.ok": "Der Anbieter antwortet ({issuer}).",
    "err.provider address must start with https://": "Die Adresse des Anbieters muss mit https:// beginnen.",
    "err.provider address, client ID and secret are needed first": "Zum Einschalten braucht es Adresse, Client-ID und Secret.",
    "err.provider unreachable": "Der Anbieter antwortet nicht.",
    "err.provider refused": "Der Anbieter hat die Anfrage abgelehnt.",
    "err.issuer mismatch": "Unter dieser Adresse antwortet kein passender Anbieter.",
    "err.no provider address": "Bitte zuerst die Adresse des Anbieters eintragen.",
    "usr.oidc": "Pocket ID",
    "sec.when": "Melden bei",
    "sec.n.ext": "jeder Anmeldung von außen",
    "sec.n.lock": "gesperrtem Konto nach Fehlversuchen",
    "sec.n.2fa": "Änderungen am zweiten Faktor und benutzten Wiederherstellungscodes",
    "sec.test": "Testnachricht",
    "sec.test.ok": "Testnachricht verschickt.",
    "sec.saved": "Gespeichert.",
    "about.license": "Lizenz",
    "about.license.hint": "Freie Software: Du darfst Funk! nutzen, ändern und weitergeben. Wer eine geänderte Fassung für andere betreibt, muss deren Quelltext offenlegen.",
    "about.links": "Mehr dazu",
    "about.source": "Quelltext",
    "upd.btn": "Neue Version {v}",
    "upd.title": "Neue Version {v}",
    "upd.intro": "Installiert ist Version {cur}. Deine Daten und Einstellungen bleiben beim Update erhalten – sie liegen im Datenordner, nicht im Container.",
    "upd.how": "So aktualisierst du",
    "upd.notes": "Was ist neu",
    "upd.release": "Alle Änderungen ↗",
    "upd.close": "Schließen",
    "upd.unraid": "Reiter Docker, beim Container auf „update ready“ klicken und „Apply update“ wählen.",
    "upd.syno": "Container Manager → Image → beim Image von Funk! „Update verfügbar“ → Aktualisieren.",
    "upd.compose": "im Ordner mit der compose.yml",
    "upd.card": "Neue Versionen",
    "upd.f.on": "Einmal am Tag nach neuen Versionen sehen",
    "upd.f.hint": "Funk! fragt dafür bei version.worldgate.de nach. Übertragen werden nur App-Name, installierte Version und Installationsart (z. B. Docker) – keine Kennung, keine Nachrichten, keine Namen. Dort werden nur Tagessummen gezählt. Dauerhaft abschalten lässt es sich auch mit VERSIONSPRUEFUNG=0.",
    "upd.f.locked": "Abgeschaltet über VERSIONSPRUEFUNG=0.",
    "upd.check": "Jetzt prüfen",
    "upd.checked": "Geprüft.",
    "upd.state.new": "Version {v} ist verfügbar (installiert: {cur}).",
    "upd.state.ok": "Aktuell: Version {cur} (zuletzt geprüft am {d}).",
    "upd.state.never": "Installiert: Version {cur}. Noch nicht geprüft.",
    "upd.state.err": "Die letzte Prüfung am {d} hat nicht geklappt (kein Internet?). Funk! versucht es morgen wieder.",
    "upd.state.off": "Installiert: Version {cur}. Die Prüfung ist aus.",
    "about.intro": "Funk! hört bei MQTT-Brokern mit, hebt auf, was dort gesagt wird, und zeigt es als Topics, Geräte und Logbuch. Anmeldung, Konten und Einstellungen funktionieren wie in den Schwester-Apps Ordnung! und Wissen!.",
    "sec.where.in": "Du bist gerade im Heimnetz angemeldet.",
    "sec.where.out": "Du bist gerade von außen angemeldet.",
    "err.invalid code": "Der Code stimmt nicht.",
    "err.second factor already on": "Der zweite Faktor ist schon eingeschaltet.",
    "err.no second factor being set up": "Bitte die Einrichtung neu beginnen.",
    "err.set up your own second factor first": "Richte zuerst für dein eigenes Konto den zweiten Faktor ein, sonst sperrst du dich von außen aus.",
    "err.ntfy address must start with http:// or https://": "Die ntfy-Adresse muss mit http:// oder https:// beginnen.",
    "err.cross-site request refused": "Anfrage von einer fremden Seite abgelehnt.",
    "err.only for personal accounts": "Das geht nur mit einem persönlichen Konto.",
    "err.not configured": "Erst eine Topic-Adresse eintragen und speichern.",
    "usr.new": "Neuer Benutzer",
    "usr.edit": "Benutzer {name} bearbeiten",
    "usr.name": "Benutzer",
    "usr.display": "Anzeigename",
    "usr.pass": "Passwort",
    "usr.pass.keep": "leer lassen = unverändert",
    "usr.role": "Rolle",
    "usr.areas": "Broker",
    "usr.admin": "Administrator (sieht alle Broker, darf Einstellungen ändern)",
    "usr.adminrole": "Admin",
    "usr.userrole": "Benutzer",
    "usr.all": "alle",
    "usr.none": "keine",
    "usr.delete.q": "Benutzer {name} wirklich löschen?",
    "perm.none": "kein Zugriff",
    "perm.read": "lesen",
    "perm.write": "lesen + senden",
    "btn.cancel": "Abbrechen",
    "btn.save": "Speichern",
    "btn.edit": "Bearbeiten",
    "btn.delete": "Löschen",
    "sys.version": "Version",
    "sys.docs": "Dokumente",
    "sys.scan": "Zuletzt eingelesen",
    "sys.texts": "Texte erkannt",
    "sys.ocr": "Seiten per Texterkennung",
    "sys.ocrstate": "Texterkennung (OCR)",
    "sys.on": "aktiv",
    "sys.off": "nicht verfügbar",
    "sys.err.title": "Dokumente ohne lesbaren Text",
    "sys.err.hint": "Diese Dokumente lassen sich öffnen, nur ihr Text fehlt in der Volltextsuche. Über Titel und Ordner findest du sie trotzdem.",
    "sys.err.password": "mit Passwort geschützt – den Text kann Funk! nicht lesen",
    "sys.err.missing": "Datei fehlte beim Lesen – wird neu versucht",
    "sys.err.damaged": "Datei beschädigt oder kein gültiges PDF",
    "sys.err.other": "Unbekannter Fehler",
    "sys.err.retry": "Erneut lesen",
    "sys.err.retried": "{n} Dokument(e) werden neu gelesen.",
    "sys.errors": "Fehler beim Lesen",
    "sys.mode": "Archiv",
    "sys.readonly": "nur lesend",
    "sys.writable": "beschreibbar",
    "sys.rescan": "Ordner jetzt neu einlesen",
    "sys.rescan.ok": "Einlesen gestartet.",
    "err.user exists": "Diesen Benutzer gibt es schon.",
    "err.invalid user name": "Nur Kleinbuchstaben, Ziffern, . _ - erlaubt.",
    "err.last administrator": "Der letzte Administrator kann nicht entfernt werden.",
    "err.wrong password": "Aktuelles Passwort stimmt nicht.",
    "err.cannot delete yourself": "Du kannst dich nicht selbst löschen.",
    "err.cannot remove your own admin role": "Die eigene Admin-Rolle kann man nicht abgeben.",
    // ---- pages of Funk! (index.html, funk.js)
    "fk.now": "jetzt",
    "fk.unit.day": "T",
    "fk.unit.year": "J",
    "fk.empty": "(leer)",
    "fk.chart.few": "Noch zu wenig Werte für eine Kurve.",
    "fk.status.nobroker": "kein Broker",
    "fk.status.down": "{names} getrennt",
    "fk.connected": "verbunden",
    "fk.disconnected": "getrennt",
    "fk.topics.count": "{n} Topics",
    "fk.tree.gone": "Nicht mehr im Baum – woanders herausgenommen.",
    "fk.favs.empty": "Noch nichts gemerkt. Am Topic auf ☆ tippen.",
    "fk.search.more": "… und {n} weitere. Genauer suchen.",
    "fk.search.none": "Nichts gefunden.",
    "fk.tree.waiting": "Noch keine Nachrichten. Funk! hört zu …",
    "fk.tree.nobroker": "Noch kein Broker eingerichtet – unter Einstellungen → Broker.",
    "fk.retained.title": "Retained: der Broker hebt die letzte Nachricht auf",
    "fk.topic.unknown": "Dieses Topic kennt Funk! (noch) nicht.",
    "fk.bytes": "{n} Bytes",
    "fk.count.one": "{n} Nachricht seit {since}",
    "fk.count.other": "{n} Nachrichten seit {since}",
    "fk.interval": "meldet sich etwa alle {span}",
    "fk.back": "Zurück",
    "fk.fav.off": "Von der Merkliste nehmen",
    "fk.fav.on": "Auf die Merkliste",
    "fk.copy.title": "Inhalt kopieren",
    "fk.copy": "Kopieren",
    "fk.send.btn": "Senden …",
    "fk.explain": "Erklären",
    "fk.more": "Mehr",
    "fk.before": "davor {when}",
    "fk.history": "Verlauf",
    "fk.value": "Wert",
    "fk.loading": "lädt …",
    "fk.last": "Letzte Nachrichten",
    "fk.inlog": "im Logbuch",
    "fk.nohistory": "Für dieses Topic hebt Funk! keinen Wortlaut auf (siehe Einstellungen → Aufbewahrung) – oder es hat seit dem Start nichts gesagt.",
    "fk.copied": "Kopiert.",
    "fk.older": "ältere Nachricht",
    "fk.newest": "neueste zeigen",
    "fk.m.copytopic": "Topic kopieren",
    "fk.topic.copied": "Topic kopiert.",
    "fk.m.inlog": "Im Logbuch zeigen",
    "fk.m.belowlog": "Alles darunter im Logbuch",
    "fk.m.forgetbranch": "Zweig aus dem Baum nehmen …",
    "fk.m.clearbranch": "Alle Retained im Zweig löschen …",
    "fk.m.forget": "Aus dem Baum nehmen …",
    "fk.m.clearone": "Retained-Nachricht löschen …",
    "fk.m.clearbelow": "Alle Retained darunter löschen …",
    "fk.forget.branch": "Zweig aus dem Baum nehmen?",
    "fk.forget.title": "Aus dem Baum nehmen?",
    "fk.forget.ok": "Herausnehmen",
    "fk.forget.below": "auch alles darunter",
    "fk.forget.text": "„{topic}“ verschwindet aus Funk!. Am Broker ändert sich nichts – sagt ein Topic wieder etwas, ist es wieder da.",
    "fk.forget.text.branch": "„{topic}“ mit allem darunter verschwindet aus Funk!. Am Broker ändert sich nichts – sagt ein Topic wieder etwas, ist es wieder da.",
    "fk.forget.done": "Herausgenommen.",
    "fk.clear.many": "{n} Retained-Nachrichten löschen?",
    "fk.clear.one": "Retained-Nachricht löschen?",
    "fk.clear.ok": "Löschen",
    "fk.clear.text": "Bei „{topic}“ schickt Funk! eine leere Retained-Nachricht; der Broker vergisst dann, was er dort aufhebt. Das betrifft alle, die dieses Topic abonnieren (etwa Home Assistant beim nächsten Start). Rückgängig machen lässt es sich nicht.",
    "fk.clear.text.below": "Unter „{topic}“ schickt Funk! eine leere Retained-Nachricht; der Broker vergisst dann, was er dort aufhebt. Das betrifft alle, die dieses Topic abonnieren (etwa Home Assistant beim nächsten Start). Rückgängig machen lässt es sich nicht.",
    "fk.clear.done": "Gelöscht: {n}.",
    "fk.explain.wait": "Die KI sieht sich das an …",
    "fk.dv.devices": "Geräte",
    "fk.dv.reachable": "erreichbar",
    "fk.dv.offline": "offline",
    "fk.dv.battery": "Akku schwach",
    "fk.dv.silent": "ungewöhnlich still",
    "fk.dv.cameras": "Kameras",
    "fk.dv.camera": "Kamera",
    "fk.dv.other": "Sonstige",
    "fk.dv.problem": "Auffällig",
    "fk.dv.fine": "In Ordnung",
    "fk.dv.nonehere": "Keine Geräte in dieser Auswahl.",
    "fk.dv.none": "Noch keine Geräte erkannt.",
    "fk.dv.asof": "Stand {time}",
    "fk.dv.every": "alle {span}",
    "fk.prob.battery": "Akku {n} %",
    "fk.prob.silent": "still seit {span}",
    "fk.m.open": "Topic öffnen",
    "fk.m.watchagain": "Wieder beachten",
    "fk.m.ignore": "Vom Wächter nicht beachten",
    "fk.ignored": "„{name}“ wird nicht mehr gemeldet. Zurücknehmen unter Einstellungen → Wächter.",
    "fk.lv.nomatch": "Nichts passt zum Filter.",
    "fk.lv.nothing": "In diesem Zeitraum ist nichts gespeichert.",
    "fk.lv.waiting": "Warte auf Nachrichten …",
    "fk.lv.skipped": "{n} übersprungen",
    "fk.lv.pick": "Bitte erst einen Zeitpunkt wählen.",
    "fk.searching": "sucht …",
    "fk.lv.around": "Was war drumherum?",
    "fk.lv.ctx": "30 s davor und danach",
    "fk.lv.ctxnone": "Nichts gespeichert (Wortlaut ist aus oder schon ausgedünnt).",
    "fk.lv.resume": "Weiter",
    "fk.lv.pause": "Anhalten",
    "fk.json.ok": "gültiges JSON",
    "fk.json.bad": "kein gültiges JSON",
    "fk.send.wild": "Beim Senden sind + und # im Topic nicht erlaubt.",
    "fk.send.emptyretain": "Leerer Inhalt mit Retain löscht die aufgehobene Nachricht am Broker. Trotzdem senden?",
    "fk.send.done": "Gesendet an {topic}.",
    "fk.tpl.title": "Als Vorlage merken",
    "fk.tpl.ok": "Merken",
    "fk.tpl.name": "Name",
    "fk.tpl.missing": "Name und Topic fehlen",
    "fk.ai.wait": "Funk! sieht nach und fragt die KI …",
    "fk.ai.moment": "Angesehen: rund um {when}",
    "fk.ki.saved": "gespeichert {hint}",
    "fk.ki.usage": "diesen Monat {n} Anfragen, {cost} $",
    "fk.off": "aus",
    "fk.br.listens": "hört {subs}",
    "fk.br.none": "Noch kein Broker. Mit „Neuer Broker“ geht es los.",
    "fk.br.edit": "Broker {name} bearbeiten",
    "fk.br.new": "Neuer Broker",
    "fk.br.passkept": "gespeichert – leer lassen = unverändert",
    "fk.br.del": "Broker „{name}“ entfernen?",
    "fk.br.del.ok": "Entfernen",
    "fk.br.del.text": "Funk! hört dort nicht mehr zu. Gespeicherte Nachrichten bleiben, bis die Aufbewahrung sie ausdünnt; die Rechte der Benutzer auf diesen Broker verschwinden.",
    "fk.br.del.forget": "auch seine Topics aus dem Baum nehmen",
    "fk.days": "{n} Tage",
    "fk.years.one": "{n} Jahr",
    "fk.years.other": "{n} Jahre",
    "fk.rt.raw": "Wortlaut",
    "fk.rt.series": "Zahlen",
    "fk.rt.state": "Letzter Stand",
    "fk.rt.sizes": "Wortlaut {raw} ({days} Tage) · Zahlen {series} · letzter Stand {state} · gerade {rate} Nachrichten/s",
    "fk.rt.sizes.day": "Wortlaut {raw} ({days} Tage, etwa {perday} je Tag) · Zahlen {series} · letzter Stand {state} · gerade {rate} Nachrichten/s",
    "fk.rt.messages": "Nachrichten",
    "fk.rt.share": "Anteil",
    "fk.rt.size": "Größe",
    "fk.rt.except": "Ausnahme …",
    "fk.rt.nothing": "Noch nichts gespeichert.",
    "fk.rt.added": "Ausnahme angelegt – noch speichern.",
    "fk.rt.asabove": "wie oben",
    "fk.remove": "Entfernen",
    "fk.rt.noex": "Keine Ausnahmen.",
    "fk.wa.nontfy": "Dort ist noch keine Adresse eingetragen.",
    "fk.none": "keine",
    "fk.ki.asking": "fragt …",
    "fk.ki.answer": "Antwort von {model} nach {s} s: „{text}“",
    "fk.ki.error": "Fehler: {error}",
    "fk.sys.purging": "dünnt aus …",
    "fk.sys.purged": "Fertig: {days} Tagesdateien und {n} Nachrichten entfernt.",
    "pg.zur-startansicht": "Zur Startansicht",
    "pg.topic-oder-inhalt-suchen": "Topic oder Inhalt suchen …",
    "pg.verbindung-und-nachrichten-je": "Verbindung und Nachrichten je Sekunde",
    "pg.seiten": "Seiten",
    "pg.geräte": "Geräte",
    "pg.live-und-verlauf": "Live und Verlauf",
    "pg.frag-funk-ki": "Frag Funk! (KI)",
    "pg.fragen": "Fragen",
    "pg.nachricht-senden": "Nachricht senden",
    "pg.senden": "Senden",
    "pg.einstellungen": "Einstellungen",
    "pg.nur-retained": "nur Retained",
    "pg.sys-zeigen": "$SYS zeigen",
    "pg.merkliste": "★ Merkliste",
    "pg.alle-aufklappen": "Alle aufklappen",
    "pg.alle-zuklappen": "Alle zuklappen",
    "pg.ziehen-ändert-die-breite": "Ziehen ändert die Breite, Doppelklick setzt sie zurück",
    "pg.links-ein-topic-wählen": "Links ein Topic wählen.",
    "pg.tipp-springt-in-die": "Tipp: <kbd>/</kbd> springt in die Suche. Ein ★ legt ein Topic auf die Merkliste.",
    "pg.auswahl": "Auswahl",
    "pg.alle-geräte": "Alle Geräte",
    "pg.auffällig": "⚠ Auffällig",
    "pg.kameras": "Kameras",
    "pg.sonstige": "Sonstige",
    "pg.gruppieren-nach": "Gruppieren nach",
    "pg.zustand": "Zustand",
    "pg.quelle": "Quelle",
    "pg.anhalten": "⏸ Anhalten",
    "pg.filter-z-b-zigbee2mqtt": "Filter, z. B. zigbee2mqtt/#  oder  -frigate/+/stats",
    "pg.nur-nachrichten-deren-inhalt": "Nur Nachrichten, deren Inhalt sich geändert hat",
    "pg.nur-änderungen": "nur Änderungen",
    "pg.auch-retained-nachrichten-zeigen": "Auch Retained-Nachrichten zeigen",
    "pg.mit-retained": "mit Retained",
    "pg.zeitpunkt": "Zeitpunkt",
    "pg.wie-weit-davor-und": "Wie weit davor und danach",
    "pg.zurückspulen": "Zurückspulen",
    "pg.zurück-zu-live": "Zurück zu live",
    "pg.zeit": "Zeit",
    "pg.inhalt": "Inhalt",
    "pg.nachrichten-je-minute-letzte": "Nachrichten je Minute, letzte Stunde",
    "pg.eine-zeile-anklicken-hier": "Eine Zeile anklicken: hier steht dann die ganze Nachricht und was kurz davor und danach kam.",
    "pg.aufbewahrung": "Aufbewahrung",
    "pg.wächter": "Wächter",
    "pg.startansicht": "Startansicht",
    "pg.topics-baum-und-nachricht": "Topics (Baum und Nachricht)",
    "pg.gilt-für-diesen-browser": "Gilt für diesen Browser. Am iPhone startet Funk! sonst mit den Geräten.",
    "pg.neuer-broker": "Neuer Broker",
    "pg.funk-hört-bei-jedem": "Funk! hört bei jedem eingeschalteten Broker alles mit, was der Zugang lesen darf. Wer welchen Broker sehen oder dorthin senden darf, steht bei den Benutzern. Ein eigener MQTT-Benutzer für Funk! ist am saubersten.",
    "pg.kurzname": "Kurzname",
    "pg.z-b-haus": "z. B. haus",
    "pg.kleinbuchstaben-ziffern-und-steht": "Kleinbuchstaben, Ziffern, - und _. Steht in Adressen und im MCP; lässt sich später nicht ändern.",
    "pg.anzeigename": "Anzeigename",
    "pg.z-b-haus-mosquitto": "z. B. Haus (Mosquitto)",
    "pg.adresse-und-port": "Adresse und Port",
    "pg.mqtt-example-org-oder": "mqtt.example.org oder 10.0.0.5",
    "pg.benutzer": "Benutzer",
    "pg.passwort": "Passwort",
    "pg.entfernen": "Entfernen",
    "pg.verschlüsselt-tls": "Verschlüsselt (TLS)",
    "pg.eigenes-zertifikat-zulassen": "eigenes Zertifikat zulassen",
    "pg.üblich-ist-port-8883": "Üblich ist Port 8883. Ohne TLS gehen Passwort und Nachrichten lesbar durchs Netz – im eigenen LAN meist hinnehmbar.",
    "pg.mithören": "Mithören",
    "pg.topic-filter-mit-komma": "Topic-Filter, mit Komma getrennt. <code>#</code> heißt alles.",
    "pg.broker-kennzahlen-sys": "Broker-Kennzahlen ($SYS)",
    "pg.farbe": "Farbe",
    "pg.eingeschaltet": "Eingeschaltet",
    "pg.was-funk-mitschreibt-und": "Was Funk! mitschreibt und wie lange. Ältere Nachrichten werden alle sechs Stunden ausgedünnt, nicht auf einmal gelöscht.",
    "pg.alles-im-wortlaut": "Alles im Wortlaut",
    "pg.jede-nachricht-vollständig-für": "Jede Nachricht vollständig – für „was kam um 03:25?“.",
    "pg.zahlen-als-verlauf": "Zahlen als Verlauf",
    "pg.nur-zahlenwerte-temperatur-akku": "Nur Zahlenwerte (Temperatur, Akku, Link …), als Mittelwerte – für Kurven.",
    "pg.letzter-stand": "Letzter Stand",
    "pg.für-immer": "für immer",
    "pg.je-topic-die-letzte": "Je Topic die letzte Nachricht und wann es zuletzt etwas sagte – für den Wächter.",
    "pg.wortlaut-behalten-tage": "Wortlaut behalten (Tage)",
    "pg.0-heißt-nur-live": "0 heißt: nur live, nichts im Wortlaut speichern.",
    "pg.zahlenverlauf-behalten-tage": "Zahlenverlauf behalten (Tage)",
    "pg.verdichtet-auf": "verdichtet auf",
    "pg.1-minute": "1 Minute",
    "pg.5-minuten": "5 Minuten",
    "pg.15-minuten": "15 Minuten",
    "pg.1-stunde": "1 Stunde",
    "pg.speicherplatz": "Speicherplatz",
    "pg.ausnahmen": "Ausnahmen",
    "pg.für-besonders-gesprächige-oder": "Für besonders gesprächige oder besonders wichtige Topics. Muster wie bei MQTT: <code>+</code> eine Ebene, <code>#</code> alles darunter. Leer heißt „wie oben“, 0 heißt „gar nicht“. „nur Änderungen“ speichert eine Nachricht nicht noch einmal, wenn sie genauso aussieht wie die davor – gut für Statusmeldungen, schlecht für Taster (zweimal „single“ sind zwei Klicks). Die erste passende Zeile gilt.",
    "pg.topic-muster": "Topic-Muster",
    "pg.wortlaut-tage": "Wortlaut (Tage)",
    "pg.zahlen-tage": "Zahlen (Tage)",
    "pg.eine-nachricht-die-genau": "Eine Nachricht, die genau so aussieht wie die davor, nicht noch einmal im Wortlaut speichern",
    "pg.ausnahme-hinzufügen": "Ausnahme hinzufügen",
    "pg.ausnahmen-speichern": "Ausnahmen speichern",
    "pg.die-gesprächigsten-topics-24": "Die gesprächigsten Topics (24 h)",
    "pg.wird-gezählt": "wird gezählt …",
    "pg.der-wächter-sieht-jede": "Der Wächter sieht jede Minute nach allen Geräten: offline, Akku schwach oder ungewöhnlich lange still. Was er findet, steht unter <a class=\"fd-link\" href=\"#/geraete\">Geräte</a> oben bei „Auffällig“.",
    "pg.wächter-einschalten": "Wächter einschalten",
    "pg.akku-schwach-unter": "Akku schwach unter (%)",
    "pg.still-wenn-länger-ruhig": "Still, wenn länger ruhig als",
    "pg.der-übliche-abstand-mindestens": "× der übliche Abstand, mindestens",
    "pg.gilt-nur-für-geräte": "Gilt nur für Geräte, die regelmäßig senden (mindestens alle",
    "pg.stunden-taster-und-bewegungsmelder": "Stunden). Taster und Bewegungsmelder melden sich nur, wenn etwas passiert – die bleiben außen vor.",
    "pg.per-ntfy-melden": "Per ntfy melden",
    "pg.neue-auffälligkeiten-und-wenn": "Neue Auffälligkeiten und wenn sie vorbei sind, an die ntfy-Adresse aus",
    "pg.sicherheit": "Sicherheit",
    "pg.nicht-beachten": "Nicht beachten",
    "pg.geräte-die-der-wächter": "Geräte, die der Wächter in Ruhe lässt. Aufnehmen geht über das Menü an der Gerätekachel.",
    "pg.keine": "keine",
    "pg.lesen-senden-erlaubt-auch": "„lesen + senden“ erlaubt auch das Senden von Nachrichten und das Löschen von Retained-Nachrichten.",
    "pg.beantwortet-fragen-in-normaler": "Beantwortet Fragen in normaler Sprache („Was war heute um 03:25?“, „Welche Geräte haben wenig Akku?“) und erklärt einzelne Nachrichten. Dafür gehen die Gerätewerte und, bei einer Frage nach einem Zeitpunkt, die Nachrichten rund um diesen Zeitpunkt an den gewählten Anbieter; mit Ollama bleibt alles im Haus. Den Zugang für KI-Assistenten (MCP) findest du unter <a class=\"fd-link\" href=\"#/einstellungen/verbindungen\" data-i18n=\"set.connections\">Verbindungen</a>.",
    "pg.ki-benutzen": "KI benutzen",
    "pg.anbieter": "Anbieter",
    "pg.openai-kompatibel": "OpenAI-kompatibel",
    "pg.adresse": "Adresse",
    "pg.nur-für-ollama-openai": "nur für Ollama / OpenAI-kompatibel",
    "pg.modell": "Modell",
    "pg.api-schlüssel": "API-Schlüssel",
    "pg.monatsgrenze-us": "Monatsgrenze (US-$)",
    "pg.ki-prüfen": "KI prüfen",
    "pg.zugang-für-ki-assistenten": "Zugang für KI-Assistenten (MCP)",
    "pg.über-diesen-zugang-kann": "Über diesen Zugang kann ein KI-Assistent wie Claude in Funk! nachsehen: Geräte und Auffälligkeiten, Topics, gespeicherte Nachrichten rund um einen Zeitpunkt, Zahlenverläufe. Mit einem Schlüssel „Lesen und schreiben“ darf er auch senden. Er meldet sich mit einem API-Schlüssel von oben an.",
    "pg.mcp-zugang-einschalten": "MCP-Zugang einschalten",
    "pg.meldungen-des-wächters-schaltest": "Meldungen des Wächters schaltest du unter <a class=\"fd-link\" href=\"#/einstellungen/waechter\">Wächter</a> ein.",
    "pg.jetzt-ausdünnen": "Jetzt ausdünnen",
    "pg.geräte2": "<i>◉</i>Geräte",
    "pg.merkliste2": "<i>★</i>Merkliste",
    "pg.vorlage": "Vorlage",
    "pg.als-vorlage-merken": "Als Vorlage merken",
    "pg.als-vorlage": "Als Vorlage …",
    "pg.vorlage-löschen": "Vorlage löschen",
    "pg.frag-funk": "Frag Funk!",
    "pg.z-b-warum-ging": "z. B. „Warum ging heute um 7:10 das Küchenlicht nicht an?“ oder „Welche Geräte haben wenig Akku?“",
    "pg.sonst-erkennt-funk-eine": "sonst erkennt Funk! eine Uhrzeit in der Frage",
    "pg.schließen": "Schließen",
    "sys.i.rate": "Nachrichten je Sekunde",
    "sys.i.stored": "Seit dem Start gespeichert",
    "sys.i.dropped": "({n} verworfen)",
    "sys.i.raw": "Wortlaut",
    "sys.i.raw.v": "{size} in {days} Tagesdateien",
    "sys.i.raw.from": "ab {date}",
    "sys.i.series": "Zahlenverlauf",
    "sys.i.state": "Letzter Stand",
    "sys.i.data": "Datenordner",
  },
  en: {
    "api.keys": "API keys",
    "api.keys.hint": "Give every program its own key, so one can be revoked on its own. “Read and write” opens everything like an administrator, “Read only” shows all areas but changes nothing.",
    "api.col.name": "Name",
    "api.col.right": "Right",
    "api.col.made": "Created",
    "api.col.last": "Last used",
    "api.none2": "No key yet. The API then only works with a signed-in browser.",
    "api.name.ph": "Name, e.g. Claude or Home Assistant",
    "api.right.write": "Read and write",
    "api.right.read": "Read only",
    "api.add": "Create key",
    "api.fresh": "This is the new key. Copy it now – it is shown only once.",
    "api.never": "never",
    "api.renew": "Renew",
    "api.renew.q": "Create a new key for “{name}”? The current one stops working at once.",
    "api.del.q2": "Delete the key “{name}”? Programs using it can no longer get in.",
    "api.saved": "“{name}” saved.",
    "err.a key with this name exists": "There is already a key with this name.",
    "err.name must have 1 to 60 characters": "The name needs 1 to 60 characters.",
    "login.user": "User",
    "login.pass": "Password",
    "login.submit": "Sign in",
    "login.error": "Sign-in failed.",
    "app.logout": "Sign out",
    "home.tip": "To the start page",
    "pv.bottom": "Show reading pane below",
    "pv.right": "Show reading pane on the right",
    "pv.lay.bottom": "Below",
    "pv.lay.right": "Right",
    "st.trash": "Trash",
    "st.trash.days": "Delete for good after",
    "st.trash.unit": "days",
    "st.trash.hint": "Deleted documents go to the trash (.papierkorb in the archive). After this period Funk! deletes them for good, once a day. 0 means never.",
    "acc.lang": "Language",
    "acc.lang.hint": "For this account, on all devices.",
    "set.general": "General",
    "set.connections": "Connections",
    "set.about": "About",
    "gen.theme": "Colour scheme",
    "gen.theme.system": "Auto (like the system)",
    "gen.theme.light": "Light",
    "gen.theme.dark": "Dark",
    "gen.theme.hint": "For this browser. The button in the top bar switches it too.",
    "gen.accent": "Colour",
    "gen.accent.hint": "The colour of the bar and the selection. Applies to this account on all devices.",
    "gen.accent.std": "The app's own",
    "accent.sonne": "Sunflower",
    "accent.mandarine": "Tangerine",
    "accent.koralle": "Coral",
    "accent.lagune": "Lagoon",
    "accent.himmel": "Sky blue",
    "accent.lavendel": "Lavender",
    "accent.limette": "Lime",
    "accent.salbei": "Sage",
    "accent.sand": "Sand",
    "accent.schiefer": "Slate",
    "acc.pw": "Password",
    "acc.new.hint": "Minimum length: {min} characters. Other devices are signed out afterwards.",
    "st.archive.q": "Switch the archive folder to {path}? Funk! then reads that folder.",
    "usr.resettotp.label": "Reset second factor",
    "usr.resettotp.hint": "When the phone is lost. The account sets it up again afterwards.",
    "sec.nets.label": "Address ranges",
    "tree.expand": "Expand all",
    "tree.collapse": "Collapse all",
    "err.folder exists": "This folder exists there already.",
    "err.folder not found": "The folder no longer exists.",
    "err.folder not empty": "There are still documents in the folder.",
    "err.folder name missing": "Please enter a name for the folder.",
    "err.a folder cannot go into itself": "A folder cannot be moved into itself.",
    "set.title": "Settings",
    "set.account": "My account",
    "set.users": "Users",
    "set.system": "System",
    "set.ai": "AI",
    "set.back": "← Back",
    "set.storage": "Storage",
    "st.intro": "Where the archive lives, how long the trash keeps things and what the areas are called. The archive folder is picked from the folders available to the container.",
    "st.area.new": "New area",
    "st.area.name.ph": "Short name, e.g. house",
    "st.area.label.ph": "Display name, e.g. House Sample Road",
    "st.area.add": "Create area",
    "st.area.hint2": "An area is a top folder in the archive and does not have to belong to an account. Who may see or fill it is set afterwards under Users.",
    "st.area.added": "Area “{name}” created. Grant rights under Settings → Users.",
    "st.area.del": "Remove empty area",
    "st.area.del.q": "Remove the empty area “{name}”?",
    "err.invalid area name": "Short name: lowercase letters, digits, dot, hyphen or underscore.",
    "err.area exists": "This area already exists.",
    "err.area contains documents": "This area holds documents and cannot be removed.",
    "err.locked": "Being edited by {by} right now.",
    "err.lock required": "The editing lock is missing. Please choose “Edit” again.",
    "err.page changed meanwhile": "The page was changed elsewhere meanwhile. Copy your text, reload the page and paste it again.",
    "err.target exists": "A file with this name already exists there.",
    "err.already in this folder": "The document is in this folder already.",
    "err.nothing changed": "Nothing changed.",
    "err.no write access": "You have no write access for this.",
    "err.archive is read-only": "The archive is mounted read-only – folders with documents can be renamed after the import.",
    "err.invalid folder name": "Invalid folder name: {name}",
    "err.file too large": "The file is too large (50 MB at most).",
    "err.file not found": "The file was not found.",
    "err.too many pins": "No more than 200 documents can be pinned.",
    "err.unknown area": "Please choose an area.",
    "err.the area is not empty": "There are still links in this area. Move or delete them first.",
    "err.the last area cannot be removed": "The last area stays.",
    "err.cannot delete": "The file could not be deleted (inbox folder read-only?).",
    "err.title missing": "Please enter a title.",
    "err.AI is disabled": "AI is not switched on in the settings.",
    "st.areas": "Areas",
    "st.areas.hint": "Display name per area. Leave empty to use the matching account’s display name or the folder name.",
    "st.archive": "Archive folder",
    "st.path": "Path",
    "st.browse": "Browse",
    "st.ok.rw": "exists · readable · writable",
    "st.ok.ro": "exists · read-only",
    "st.missing": "missing or not readable",
    "st.files": "{n} files inside",
    "st.saved": "Saved.",
    "st.choose": "Choose this folder",
    "st.up": "one level up",
    "st.roots": "Available folders",
    "st.nodirs": "no subfolders",
    "err.archive folder not readable": "The archive folder is missing or not readable.",
    "err.absolute path required": "Please enter a full path (starting with /).",
    "ai.clearkey": "Remove",
    "err.no API key": "No API key stored.",
    "err.API key rejected": "The API key was rejected.",
    "err.monthly limit reached": "The monthly limit has been reached.",
    "err.no server address": "The server address is missing.",
    "err.cannot reach the Anthropic API": "The Anthropic API cannot be reached.",
    "err.unknown model": "The provider does not know the model “{model}”.",
    "err.not an Anthropic key": "This is not an Anthropic key (those start with sk-ant-). Did a password manager fill the field?",
    "acc.who": "Signed in as {name}",
    "acc.old": "Current password",
    "acc.new": "New password",
    "acc.change": "Change password",
    "acc.ok": "Password changed.",
    "login.code": "Code from the app",
    "login.code.hint": "Or one of your recovery codes.",
    "login.need.code": "Please enter the code from your authenticator app.",
    "login.bad.code": "The code is wrong or was already used.",
    "login.locked": "Too many failed attempts. Please try again in {s} seconds.",
    "login.need.2fa": "From outside, signing in needs a second factor. Set it up at home under Settings → My account.",
    "acc.ok.out": "Password changed. {n} other devices were signed out.",
    "mfa.title": "Second factor",
    "mfa.state.on": "On. From outside, Funk! asks for the code from the app. {n} recovery codes left.",
    "mfa.state.off": "Not set up. With a second factor, a stolen password is no longer enough to get in from outside.",
    "mfa.setup": "Set up",
    "mfa.scan": "Scan the code with an authenticator app (for example Bitwarden, 2FAS, Aegis or Google Authenticator), then enter the six digits it shows.",
    "mfa.manual": "Or enter it by hand:",
    "mfa.confirm": "Turn on",
    "mfa.codes.hint": "Your recovery codes. Each gets you in once if your phone is gone. Store them safely now, for example in your password manager. Funk! will not show them again.",
    "mfa.copy": "Copy",
    "mfa.copied": "Copied.",
    "mfa.done": "I have saved them",
    "mfa.renew": "New recovery codes",
    "mfa.off": "Turn off second factor",
    "mfa.code.or": "Code or recovery code",
    "mfa.off.btn": "Turn off",
    "mfa.off.q": "Really turn off the second factor? From outside, the password alone will be enough again.",
    "mfa.off.ok": "The second factor is off.",
    "ses.title": "Signed-in devices",
    "ses.others": "Sign out all others",
    "ses.this": "this device",
    "ses.out": "from outside",
    "ses.in": "home network",
    "ses.mfa": "with code",
    "ses.seen": "last seen {time}",
    "ses.since": "signed in {time}",
    "ses.end": "Sign out",
    "ses.ended": "{n} devices signed out.",
    "usr.mfa": "Second factor",
    "usr.mfa.on": "on",
    "usr.mfa.off": "off",
    "usr.signout": "Sign out on all devices",
    "usr.resettotp": "Reset second factor (if the phone is lost)",
    "set.security": "Security",
    "setup.intro": "Welcome! There is no account yet. Create the first administrator now – more accounts follow later under Settings → Users.",
    "setup.name": "Display name",
    "setup.pass2": "Repeat password",
    "setup.hint": "At least 8 characters. If the app can be reached from the internet, choose a longer one and set up the second factor afterwards under My account.",
    "setup.submit": "Create account",
    "setup.mismatch": "The two passwords differ.",
    "setup.short": "The password is too short (minimum length: {min}).",
    "setup.badname": "User name: lowercase letters, digits, dot, hyphen and underscore only.",
    "setup.outside": "The first setup only works from the home network. Open Funk! at home or through the VPN.",
    "setup.done": "There is an account already – please sign in.",
    "sys.work": "Background work",
    "sys.f.ocr": "Text recognition for scans",
    "sys.f.ocr.hint": "Reads text from scanned pages so the search finds them. Off: only documents with embedded text become searchable.",
    "sys.f.lang": "Languages",
    "sys.f.pages": "At most pages per document",
    "sys.f.rescan": "Rescan every (min.)",
    "sys.f.workers": "Documents read at the same time",
    "sys.f.hint": "Changes apply at once, no restart. Documents already read are not read again.",
    "sys.f.defaults": "Defaults",
    "sys.f.langs": "Installed: {list}. Join several with +, e.g. deu+eng.",
    "sys.f.nolangs": "Tesseract is not installed, text recognition is not possible.",
    "sys.f.cpus": "The machine has {n} cores. More at once is faster but loads the server more.",
    "sec.nets": "Home network",
    "sec.nets.hint": "Address ranges that count as “at home” (LAN, VPN). Everything else is “outside”. Leave empty for the default.",
    "sec.nets.here": "Your address right now: {ip} ({where}).",
    "sec.nets.in": "counts as home",
    "sec.nets.out": "counts as outside",
    "err.own address": "Your own address {ip} would then no longer count as home. Include its range.",
    "err.not a network": "“{net}” is not an address range (example: 192.168.1.0/24).",
    "err.range": "Please a number from {low} to {high}.",
    "err.languages like deu+eng": "Please give languages like deu+eng.",
    "set.api": "API",
    "api.intro": "Everything the interface does is also available through the REST API under /api/, for scripts, shortcuts or Home Assistant.",
    "api.copy": "Copy",
    "api.del": "Delete",
    "api.copied": "Key copied",
    "api.ref": "All endpoints",
    "api.ref.hint": "Funk! describes its own API: every endpoint with parameters and response, to try out right in the browser (with your sign-in).",
    "api.open": "Open API reference",
    "api.guide": "Guide with examples",
    "sec.policy": "Sign-in",
    "sec.ext": "From outside only with a second factor",
    "sec.ext.hint": "Accounts without a second factor can then sign in only from the home network. This can only be turned on once your own account has one.",
    "sec.int": "Ask for the second factor at home too",
    "sec.int.hint": "Otherwise the password is enough at home. From outside, Funk! always asks for the code if an account has a second factor.",
    "sec.min": "Minimum password length",
    "sec.min.hint": "Applies to new passwords, existing ones stay valid. If Funk! can be reached from the internet, long passwords and a second factor are a good idea.",
    "sec.without": "Still without a second factor: {names}. These accounts will then only get in from the home network.",
    "sec.ntfy": "Notifications via ntfy",
    "sec.url": "Topic address",
    "sec.token": "Access token",
    "sec.token.set": "saved – leave empty = unchanged",
    "login.or": "or",
    "login.oidc": "Sign in with {name}",
    "login.oidc.unreachable": "{name} is not answering right now. Please sign in here with user and password.",
    "login.oidc.noaccount": "There is no account for you here yet. Please ask the administrator.",
    "login.oidc.denied": "Signing in with {name} was cancelled.",
    "login.oidc.expired": "Signing in took too long. Please try again.",
    "login.oidc.failed": "Signing in with {name} did not work. Please try again.",
    "login.oidc.confirm": "To link your account with {name}, please sign in once with user and password. The rest happens by itself.",
    "login.oidc.nopassword": "{name} knows you, but your account here is not linked yet and has no password. Please ask the administrator for one, then try again.",
    "err.damaged file": "One of the app’s files is damaged. It has been left as it is; the log has the details.",
    "err.an administrator needs a password before the provider changes": "Please give an administrator a password first. Otherwise nobody could get in after the provider changes.",
    "err.monthly limit must be 0 or more": "The monthly limit cannot be negative. 0 means no limit.",
    "err.server address must start with http:// or https://": "The server address must start with http:// or https://.",
    "err.API key belongs to another provider or address": "The API key belongs to another provider or address. Please enter it again for this one.",
    "err.field": "The field “{field}” is not accepted: {why}",
    "oidc.title": "Sign-in through Pocket ID",
    "oidc.intro": "Instead of user and password, people sign in with their passkey at Pocket ID (or another OpenID Connect provider). User and password always keep working – so you get in even when the provider is down.",
    "oidc.on": "Turn on",
    "oidc.on.hint": "The sign-in page then shows a second button.",
    "oidc.issuer": "Provider address",
    "oidc.client": "Client ID",
    "oidc.secret": "Client secret",
    "oidc.callback": "Callback address",
    "oidc.copy": "Copy",
    "oidc.copied": "Copied.",
    "oidc.callback.hint": "Enter this at the provider (in Pocket ID: the client's callback URL).",
    "oidc.name": "Text on the button",
    "oidc.name.hint": "“Sign in with …”.",
    "oidc.create": "Create new accounts",
    "oidc.create.hint": "Someone signing in through the provider for the first time gets a plain account without administrator rights. An account with the same user name is linked. Off: existing accounts only.",
    "oidc.linked": "Linked: {names}",
    "oidc.linked.none": "No account linked yet – that happens at the first sign-in through the provider.",
    "oidc.test": "Check connection",
    "oidc.test.ok": "The provider answers ({issuer}).",
    "err.provider address must start with https://": "The provider address must start with https://.",
    "err.provider address, client ID and secret are needed first": "Turning it on needs address, client ID and secret.",
    "err.provider unreachable": "The provider does not answer.",
    "err.provider refused": "The provider refused the request.",
    "err.issuer mismatch": "No matching provider answers at this address.",
    "err.no provider address": "Please enter the provider address first.",
    "usr.oidc": "Pocket ID",
    "sec.when": "Notify on",
    "sec.n.ext": "every sign-in from outside",
    "sec.n.lock": "an account locked after failed attempts",
    "sec.n.2fa": "changes to the second factor and used recovery codes",
    "sec.test": "Test message",
    "sec.test.ok": "Test message sent.",
    "sec.saved": "Saved.",
    "about.license": "Licence",
    "about.license.hint": "Free software: you may use, change and pass on Funk!. Whoever runs a changed version for others must publish its source code.",
    "about.links": "More",
    "about.source": "Source code",
    "upd.btn": "New version {v}",
    "upd.title": "New version {v}",
    "upd.intro": "Installed: version {cur}. Your data and settings are kept during the update – they live in the data folder, not in the container.",
    "upd.how": "How to update",
    "upd.notes": "What’s new",
    "upd.release": "All changes ↗",
    "upd.close": "Close",
    "upd.unraid": "Docker tab, click “update ready” on the container and choose “Apply update”.",
    "upd.syno": "Container Manager → Image → “Update available” on the Funk! image → Update.",
    "upd.compose": "in the folder with the compose.yml",
    "upd.card": "New versions",
    "upd.f.on": "Look for new versions once a day",
    "upd.f.hint": "Funk! asks version.worldgate.de. Only the app name, the installed version and the kind of installation (e.g. Docker) are sent – no identifier, no messages, no names. Only daily totals are counted there. Switch it off for good with VERSIONSPRUEFUNG=0.",
    "upd.f.locked": "Switched off by VERSIONSPRUEFUNG=0.",
    "upd.check": "Check now",
    "upd.checked": "Checked.",
    "upd.state.new": "Version {v} is available (installed: {cur}).",
    "upd.state.ok": "Up to date: version {cur} (last checked {d}).",
    "upd.state.never": "Installed: version {cur}. Not checked yet.",
    "upd.state.err": "The last check on {d} failed (no internet?). Funk! tries again tomorrow.",
    "upd.state.off": "Installed: version {cur}. The check is off.",
    "about.intro": "Funk! listens to MQTT brokers, keeps what they say and shows it as topics, devices and a log. Sign-in, accounts and settings work like in the sister apps Ordnung! and Wissen!.",
    "sec.where.in": "You are signed in from the home network.",
    "sec.where.out": "You are signed in from outside.",
    "err.invalid code": "The code is wrong.",
    "err.second factor already on": "The second factor is already on.",
    "err.no second factor being set up": "Please start the setup again.",
    "err.set up your own second factor first": "Set up the second factor for your own account first, or you would lock yourself out from outside.",
    "err.ntfy address must start with http:// or https://": "The ntfy address must start with http:// or https://.",
    "err.cross-site request refused": "Request from a foreign page refused.",
    "err.only for personal accounts": "This only works with a personal account.",
    "err.not configured": "Enter a topic address and save first.",
    "usr.new": "New user",
    "usr.edit": "Edit user {name}",
    "usr.name": "User",
    "usr.display": "Display name",
    "usr.pass": "Password",
    "usr.pass.keep": "leave empty = unchanged",
    "usr.role": "Role",
    "usr.areas": "Areas",
    "usr.admin": "Administrator (sees all brokers, may change settings)",
    "usr.adminrole": "Admin",
    "usr.userrole": "User",
    "usr.all": "all",
    "usr.none": "none",
    "usr.delete.q": "Really delete user {name}?",
    "perm.none": "no access",
    "perm.read": "read",
    "perm.write": "read + write",
    "btn.cancel": "Cancel",
    "btn.save": "Save",
    "btn.edit": "Edit",
    "btn.delete": "Delete",
    "sys.version": "Version",
    "sys.docs": "Documents",
    "sys.scan": "Last scan",
    "sys.texts": "Texts extracted",
    "sys.ocr": "Pages via OCR",
    "sys.ocrstate": "Text recognition (OCR)",
    "sys.on": "active",
    "sys.off": "not available",
    "sys.err.title": "Documents without readable text",
    "sys.err.hint": "These documents open fine, only their text is missing from the full-text search. Title and folder still find them.",
    "sys.err.password": "password-protected – Funk! cannot read the text",
    "sys.err.missing": "file was missing while reading – will be retried",
    "sys.err.damaged": "file damaged or not a valid PDF",
    "sys.err.other": "Unknown error",
    "sys.err.retry": "Read again",
    "sys.err.retried": "{n} document(s) are being read again.",
    "sys.errors": "Read errors",
    "sys.mode": "Archive",
    "sys.readonly": "read-only",
    "sys.writable": "writable",
    "sys.rescan": "Rescan folders now",
    "sys.rescan.ok": "Scan started.",
    "err.user exists": "This user already exists.",
    "err.invalid user name": "Only lowercase letters, digits, . _ - allowed.",
    "err.last administrator": "The last administrator cannot be removed.",
    "err.wrong password": "Current password is wrong.",
    "err.cannot delete yourself": "You cannot delete yourself.",
    "err.cannot remove your own admin role": "You cannot give up your own admin role.",
    // ---- pages of Funk! (index.html, funk.js)
    "fk.now": "now",
    "fk.unit.day": "d",
    "fk.unit.year": "y",
    "fk.empty": "(empty)",
    "fk.chart.few": "Not enough values for a chart yet.",
    "fk.status.nobroker": "no broker",
    "fk.status.down": "{names} disconnected",
    "fk.connected": "connected",
    "fk.disconnected": "disconnected",
    "fk.topics.count": "{n} topics",
    "fk.tree.gone": "No longer in the tree – removed elsewhere.",
    "fk.favs.empty": "Nothing on the watchlist yet. Tap ☆ on a topic.",
    "fk.search.more": "… and {n} more. Narrow the search.",
    "fk.search.none": "Nothing found.",
    "fk.tree.waiting": "No messages yet. Funk! is listening …",
    "fk.tree.nobroker": "No broker set up yet – go to Settings → Brokers.",
    "fk.retained.title": "Retained: the broker keeps the last message",
    "fk.topic.unknown": "Funk! does not know this topic (yet).",
    "fk.bytes": "{n} bytes",
    "fk.count.one": "{n} message since {since}",
    "fk.count.other": "{n} messages since {since}",
    "fk.interval": "reports about every {span}",
    "fk.back": "Back",
    "fk.fav.off": "Remove from watchlist",
    "fk.fav.on": "Add to watchlist",
    "fk.copy.title": "Copy payload",
    "fk.copy": "Copy",
    "fk.send.btn": "Send …",
    "fk.explain": "Explain",
    "fk.more": "More",
    "fk.before": "previous {when}",
    "fk.history": "History",
    "fk.value": "Value",
    "fk.loading": "loading …",
    "fk.last": "Recent messages",
    "fk.inlog": "in the log",
    "fk.nohistory": "Funk! keeps no full messages for this topic (see Settings → Retention) – or it has said nothing since the start.",
    "fk.copied": "Copied.",
    "fk.older": "older message",
    "fk.newest": "show latest",
    "fk.m.copytopic": "Copy topic",
    "fk.topic.copied": "Topic copied.",
    "fk.m.inlog": "Show in the log",
    "fk.m.belowlog": "Everything below in the log",
    "fk.m.forgetbranch": "Remove branch from the tree …",
    "fk.m.clearbranch": "Clear all retained in this branch …",
    "fk.m.forget": "Remove from the tree …",
    "fk.m.clearone": "Clear retained message …",
    "fk.m.clearbelow": "Clear all retained below …",
    "fk.forget.branch": "Remove branch from the tree?",
    "fk.forget.title": "Remove from the tree?",
    "fk.forget.ok": "Remove",
    "fk.forget.below": "everything below as well",
    "fk.forget.text": "“{topic}” disappears from Funk!. Nothing changes on the broker – once a topic speaks again, it is back.",
    "fk.forget.text.branch": "“{topic}” and everything below disappears from Funk!. Nothing changes on the broker – once a topic speaks again, it is back.",
    "fk.forget.done": "Removed.",
    "fk.clear.many": "Clear {n} retained messages?",
    "fk.clear.one": "Clear retained message?",
    "fk.clear.ok": "Clear",
    "fk.clear.text": "Funk! sends an empty retained message to “{topic}”; the broker then forgets what it keeps there. This affects everyone subscribed to this topic (Home Assistant at its next start, for example). It cannot be undone.",
    "fk.clear.text.below": "Below “{topic}”, Funk! sends empty retained messages; the broker then forgets what it keeps there. This affects everyone subscribed to these topics (Home Assistant at its next start, for example). It cannot be undone.",
    "fk.clear.done": "Cleared: {n}.",
    "fk.explain.wait": "The AI is taking a look …",
    "fk.dv.devices": "devices",
    "fk.dv.reachable": "reachable",
    "fk.dv.offline": "offline",
    "fk.dv.battery": "battery low",
    "fk.dv.silent": "unusually quiet",
    "fk.dv.cameras": "Cameras",
    "fk.dv.camera": "camera",
    "fk.dv.other": "Other",
    "fk.dv.problem": "Attention",
    "fk.dv.fine": "Fine",
    "fk.dv.nonehere": "No devices in this selection.",
    "fk.dv.none": "No devices recognised yet.",
    "fk.dv.asof": "As of {time}",
    "fk.dv.every": "every {span}",
    "fk.prob.battery": "Battery {n} %",
    "fk.prob.silent": "quiet for {span}",
    "fk.m.open": "Open topic",
    "fk.m.watchagain": "Watch again",
    "fk.m.ignore": "Ignore in Watch",
    "fk.ignored": "“{name}” is no longer reported. Undo under Settings → Watch.",
    "fk.lv.nomatch": "Nothing matches the filter.",
    "fk.lv.nothing": "Nothing is stored for this period.",
    "fk.lv.waiting": "Waiting for messages …",
    "fk.lv.skipped": "{n} skipped",
    "fk.lv.pick": "Please pick a point in time first.",
    "fk.searching": "searching …",
    "fk.lv.around": "What happened around it?",
    "fk.lv.ctx": "30 s before and after",
    "fk.lv.ctxnone": "Nothing stored (full messages are off or already thinned out).",
    "fk.lv.resume": "Resume",
    "fk.lv.pause": "Pause",
    "fk.json.ok": "valid JSON",
    "fk.json.bad": "not valid JSON",
    "fk.send.wild": "+ and # are not allowed in the topic when sending.",
    "fk.send.emptyretain": "An empty payload with retain clears the kept message on the broker. Send anyway?",
    "fk.send.done": "Sent to {topic}.",
    "fk.tpl.title": "Save as template",
    "fk.tpl.ok": "Save",
    "fk.tpl.name": "Name",
    "fk.tpl.missing": "Name and topic are missing",
    "fk.ai.wait": "Funk! is looking and asking the AI …",
    "fk.ai.moment": "Looked at: around {when}",
    "fk.ki.saved": "saved {hint}",
    "fk.ki.usage": "this month {n} requests, {cost} $",
    "fk.off": "off",
    "fk.br.listens": "listens to {subs}",
    "fk.br.none": "No broker yet. Start with “New broker”.",
    "fk.br.edit": "Edit broker {name}",
    "fk.br.new": "New broker",
    "fk.br.passkept": "saved – leave empty to keep",
    "fk.br.del": "Remove broker “{name}”?",
    "fk.br.del.ok": "Remove",
    "fk.br.del.text": "Funk! stops listening there. Stored messages stay until retention thins them out; users’ rights on this broker are removed.",
    "fk.br.del.forget": "also remove its topics from the tree",
    "fk.days": "{n} days",
    "fk.years.one": "{n} year",
    "fk.years.other": "{n} years",
    "fk.rt.raw": "Full messages",
    "fk.rt.series": "Numbers",
    "fk.rt.state": "Latest state",
    "fk.rt.sizes": "Full messages {raw} ({days} days) · numbers {series} · latest state {state} · now {rate} messages/s",
    "fk.rt.sizes.day": "Full messages {raw} ({days} days, about {perday} per day) · numbers {series} · latest state {state} · now {rate} messages/s",
    "fk.rt.messages": "Messages",
    "fk.rt.share": "Share",
    "fk.rt.size": "Size",
    "fk.rt.except": "Exception …",
    "fk.rt.nothing": "Nothing stored yet.",
    "fk.rt.added": "Exception added – remember to save.",
    "fk.rt.asabove": "as above",
    "fk.remove": "Remove",
    "fk.rt.noex": "No exceptions.",
    "fk.wa.nontfy": "No address has been entered there yet.",
    "fk.none": "none",
    "fk.ki.asking": "asking …",
    "fk.ki.answer": "Answer from {model} after {s} s: “{text}”",
    "fk.ki.error": "Error: {error}",
    "fk.sys.purging": "thinning out …",
    "fk.sys.purged": "Done: {days} day files and {n} messages removed.",
    "pg.zur-startansicht": "To the start view",
    "pg.topic-oder-inhalt-suchen": "Search topic or content …",
    "pg.verbindung-und-nachrichten-je": "Connection and messages per second",
    "pg.seiten": "Pages",
    "pg.geräte": "Devices",
    "pg.live-und-verlauf": "Live and history",
    "pg.frag-funk-ki": "Ask Funk! (AI)",
    "pg.fragen": "Ask",
    "pg.nachricht-senden": "Send a message",
    "pg.senden": "Send",
    "pg.einstellungen": "Settings",
    "pg.nur-retained": "retained only",
    "pg.sys-zeigen": "show $SYS",
    "pg.merkliste": "★ Watchlist",
    "pg.alle-aufklappen": "Expand all",
    "pg.alle-zuklappen": "Collapse all",
    "pg.ziehen-ändert-die-breite": "Drag to change the width, double-click to reset it",
    "pg.links-ein-topic-wählen": "Pick a topic on the left.",
    "pg.tipp-springt-in-die": "Tip: <kbd>/</kbd> jumps to the search. A ★ puts a topic on the watchlist.",
    "pg.auswahl": "Selection",
    "pg.alle-geräte": "All devices",
    "pg.auffällig": "⚠ Attention",
    "pg.kameras": "Cameras",
    "pg.sonstige": "Other",
    "pg.gruppieren-nach": "Group by",
    "pg.zustand": "State",
    "pg.quelle": "Source",
    "pg.anhalten": "⏸ Pause",
    "pg.filter-z-b-zigbee2mqtt": "Filter, e.g. zigbee2mqtt/#  or  -frigate/+/stats",
    "pg.nur-nachrichten-deren-inhalt": "Only messages whose content has changed",
    "pg.nur-änderungen": "changes only",
    "pg.auch-retained-nachrichten-zeigen": "Show retained messages too",
    "pg.mit-retained": "with retained",
    "pg.zeitpunkt": "Point in time",
    "pg.wie-weit-davor-und": "How far before and after",
    "pg.zurückspulen": "Rewind",
    "pg.zurück-zu-live": "Back to live",
    "pg.zeit": "Time",
    "pg.inhalt": "Content",
    "pg.nachrichten-je-minute-letzte": "Messages per minute, last hour",
    "pg.eine-zeile-anklicken-hier": "Click a line: the whole message shows up here, with what came just before and after.",
    "pg.aufbewahrung": "Retention",
    "pg.wächter": "Watch",
    "pg.startansicht": "Start view",
    "pg.topics-baum-und-nachricht": "Topics (tree and message)",
    "pg.gilt-für-diesen-browser": "For this browser. On the iPhone Funk! otherwise starts with the devices.",
    "pg.neuer-broker": "New broker",
    "pg.funk-hört-bei-jedem": "Funk! listens to everything the login may read on every enabled broker. Who may see a broker or send to it is set for each user. A dedicated MQTT user for Funk! is the cleanest way.",
    "pg.kurzname": "Short name",
    "pg.z-b-haus": "e.g. home",
    "pg.kleinbuchstaben-ziffern-und-steht": "Lower-case letters, digits, - and _. Used in addresses and in MCP; cannot be changed later.",
    "pg.anzeigename": "Display name",
    "pg.z-b-haus-mosquitto": "e.g. Home (Mosquitto)",
    "pg.adresse-und-port": "Address and port",
    "pg.mqtt-example-org-oder": "mqtt.example.org or 10.0.0.5",
    "pg.benutzer": "User",
    "pg.passwort": "Password",
    "pg.entfernen": "Remove",
    "pg.verschlüsselt-tls": "Encrypted (TLS)",
    "pg.eigenes-zertifikat-zulassen": "allow a self-signed certificate",
    "pg.üblich-ist-port-8883": "Port 8883 is usual. Without TLS, password and messages travel the network in plain text – usually acceptable on your own LAN.",
    "pg.mithören": "Listen to",
    "pg.topic-filter-mit-komma": "Topic filters, separated by commas. <code>#</code> means everything.",
    "pg.broker-kennzahlen-sys": "Broker statistics ($SYS)",
    "pg.farbe": "Colour",
    "pg.eingeschaltet": "Enabled",
    "pg.was-funk-mitschreibt-und": "What Funk! records and for how long. Older messages are thinned out every six hours, not deleted all at once.",
    "pg.alles-im-wortlaut": "Everything word for word",
    "pg.jede-nachricht-vollständig-für": "Every message in full – for “what came in at 03:25?”.",
    "pg.zahlen-als-verlauf": "Numbers as history",
    "pg.nur-zahlenwerte-temperatur-akku": "Numbers only (temperature, battery, link …), as averages – for charts.",
    "pg.letzter-stand": "Latest state",
    "pg.für-immer": "forever",
    "pg.je-topic-die-letzte": "For each topic the last message and when it last said something – for the watch.",
    "pg.wortlaut-behalten-tage": "Keep full messages (days)",
    "pg.0-heißt-nur-live": "0 means: live only, store no full messages.",
    "pg.zahlenverlauf-behalten-tage": "Keep number history (days)",
    "pg.verdichtet-auf": "condensed to",
    "pg.1-minute": "1 minute",
    "pg.5-minuten": "5 minutes",
    "pg.15-minuten": "15 minutes",
    "pg.1-stunde": "1 hour",
    "pg.speicherplatz": "Storage",
    "pg.ausnahmen": "Exceptions",
    "pg.für-besonders-gesprächige-oder": "For especially chatty or especially important topics. Patterns as in MQTT: <code>+</code> one level, <code>#</code> everything below. Empty means “as above”, 0 means “not at all”. “changes only” does not store a message again if it looks exactly like the one before – good for status messages, bad for buttons (two “single” are two clicks). The first matching line applies.",
    "pg.topic-muster": "Topic pattern",
    "pg.wortlaut-tage": "Full (days)",
    "pg.zahlen-tage": "Numbers (days)",
    "pg.eine-nachricht-die-genau": "Do not store a message in full again if it looks exactly like the one before",
    "pg.ausnahme-hinzufügen": "Add exception",
    "pg.ausnahmen-speichern": "Save exceptions",
    "pg.die-gesprächigsten-topics-24": "The chattiest topics (24 h)",
    "pg.wird-gezählt": "counting …",
    "pg.der-wächter-sieht-jede": "Every minute the watch checks all devices: offline, low battery or unusually quiet for long. What it finds shows up under <a class=\"fd-link\" href=\"#/geraete\">Devices</a> at the top, under “Attention”.",
    "pg.wächter-einschalten": "Turn on the watch",
    "pg.akku-schwach-unter": "Low battery below (%)",
    "pg.still-wenn-länger-ruhig": "Quiet when silent for longer than",
    "pg.der-übliche-abstand-mindestens": "× the usual interval, at least",
    "pg.gilt-nur-für-geräte": "Only for devices that report regularly (at least every",
    "pg.stunden-taster-und-bewegungsmelder": "hours). Buttons and motion sensors only speak up when something happens – they are left out.",
    "pg.per-ntfy-melden": "Report via ntfy",
    "pg.neue-auffälligkeiten-und-wenn": "New findings, and when they are over, go to the ntfy address from",
    "pg.sicherheit": "Security",
    "pg.nicht-beachten": "Ignored",
    "pg.geräte-die-der-wächter": "Devices the watch leaves alone. Add one through the menu on its device tile.",
    "pg.keine": "none",
    "pg.lesen-senden-erlaubt-auch": "“read + send” also allows sending messages and clearing retained messages.",
    "pg.beantwortet-fragen-in-normaler": "Answers questions in plain language (“What happened today at 03:25?”, “Which devices are low on battery?”) and explains single messages. For this the device values and, for a question about a point in time, the messages around that moment go to the chosen provider; with Ollama everything stays at home. The access for AI assistants (MCP) is under <a class=\"fd-link\" href=\"#/einstellungen/verbindungen\">Connections</a>.",
    "pg.ki-benutzen": "Use AI",
    "pg.anbieter": "Provider",
    "pg.openai-kompatibel": "OpenAI-compatible",
    "pg.adresse": "Address",
    "pg.nur-für-ollama-openai": "only for Ollama / OpenAI-compatible",
    "pg.modell": "Model",
    "pg.api-schlüssel": "API key",
    "pg.monatsgrenze-us": "Monthly limit (US$)",
    "pg.ki-prüfen": "Check AI",
    "pg.zugang-für-ki-assistenten": "Access for AI assistants (MCP)",
    "pg.über-diesen-zugang-kann": "Through this access an AI assistant such as Claude can look things up in Funk!: devices and findings, topics, stored messages around a point in time, number histories. With a “Read and write” key it may also send. It signs in with an API key from above.",
    "pg.mcp-zugang-einschalten": "Turn on MCP access",
    "pg.meldungen-des-wächters-schaltest": "You turn on reports from the watch under <a class=\"fd-link\" href=\"#/einstellungen/waechter\">Watch</a>.",
    "pg.jetzt-ausdünnen": "Thin out now",
    "pg.geräte2": "<i>◉</i>Devices",
    "pg.merkliste2": "<i>★</i>Watchlist",
    "pg.vorlage": "Template",
    "pg.als-vorlage-merken": "Keep as a template",
    "pg.als-vorlage": "Save as template …",
    "pg.vorlage-löschen": "Delete template",
    "pg.frag-funk": "Ask Funk!",
    "pg.z-b-warum-ging": "e.g. “Why didn’t the kitchen light come on at 7:10 today?” or “Which devices are low on battery?”",
    "pg.sonst-erkennt-funk-eine": "otherwise Funk! picks up a time in the question",
    "pg.schließen": "Close",
    "sys.i.rate": "Messages per second",
    "sys.i.stored": "Stored since start",
    "sys.i.dropped": "({n} dropped)",
    "sys.i.raw": "Full messages",
    "sys.i.raw.v": "{size} in {days} daily files",
    "sys.i.raw.from": "from {date}",
    "sys.i.series": "Number history",
    "sys.i.state": "Latest state",
    "sys.i.data": "Data folder",
  },
};
const LANGS = ['de', 'en', 'fr', 'it'];
// the account's choice (remembered in this browser), else the browser language
let LANG = (() => {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem('funk.lang')); } catch { /* none */ }
  if (LANGS.includes(saved)) return saved;
  const nav = (navigator.language || 'de').slice(0, 2).toLowerCase();
  return LANGS.includes(nav) ? nav : 'en';
})();
let PW_MIN = 8;          // shortest new password, set under Settings → Security; fills {min} in every text
const t = (key, vars = {}) =>
  ((I18N[LANG] || {})[key] || (LANG !== 'de' && I18N.en[key]) || I18N.de[key] || key).replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? (k === 'min' ? PW_MIN : ''));

function passwordRule(min) {
  PW_MIN = min;
  for (const id of ['pw-new', 'usr-pass']) $(id).minLength = min;
  $('pw-hint').textContent = t('acc.new.hint');
}

function applyI18n() {
  document.documentElement.lang = LANG;
  // texts with a link or <code> inside: our own dictionary, so innerHTML is safe; first, so that a
  // data-i18n inside it is translated as well
  document.querySelectorAll('[data-i18n-html]').forEach(el => { el.innerHTML = t(el.dataset.i18nHtml); });
  document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll('[data-i18n-aria]').forEach(el => { el.setAttribute('aria-label', t(el.dataset.i18nAria)); });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
    el.placeholder = t(el.dataset.i18nPlaceholder);
  });
  document.querySelectorAll('[data-i18n-title]').forEach(el => { el.title = t(el.dataset.i18nTitle); });
}


// --------------------------------------------------------------- storage

const store = {
  get(key, fallback) {
    try { const v = localStorage.getItem('funk.' + key); return v === null ? fallback : JSON.parse(v); }
    catch { return fallback; }
  },
  set(key, value) {
    try { localStorage.setItem('funk.' + key, JSON.stringify(value)); } catch { /* ignore */ }
  },
};

// ------------------------------------------------------------------- api

// this tab, so that it can skip the change events it caused itself (see Live)
const CLIENT_ID = (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now());

async function api(path, options = {}) {
  const res = await fetch('api/' + path, {
    credentials: 'same-origin',
    ...options,
    headers: { 'X-Client-Id': CLIENT_ID, ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...(options.headers || {}) },
  });
  if (res.status === 401) { showLogin(); throw new Error('unauthorized'); }
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    let info = null;
    try { detail = (await res.json()).detail || detail; } catch { /* keep */ }
    if (Array.isArray(detail)) {       // a field the server does not take: say which one
      const f = detail[0] || {};
      detail = t('err.field', { field: (f.loc || []).filter(x => typeof x === 'string' && x !== 'body').pop() || '?', why: f.msg || '' });
    }
    if (detail && typeof detail === 'object') { info = detail; detail = detail.code || `${res.status}`; }
    const err = new Error(detail);
    err.status = res.status;
    err.info = info;
    throw err;
  }
  return res.json();
}

// ----------------------------------------------------------------- state

const State = {
  areas: [],        // [{name, label}] – filled from the tree; accounts get rights per area
  me: null,
  status: null,
  canWrite: false,
};

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const areaColor = name => (State.areas.find(a => a.name === name) || {}).color || '#0070f2';
const areaLabel = name => (State.areas.find(a => a.name === name) || {}).label || name;
const errText = e => {
  const k = 'err.' + e.message;
  if (e.message.startsWith('password too short')) return t('setup.short');
  if (I18N[LANG][k] || I18N.en[k] || I18N.de[k]) return t(k);
  const own = /^your own address (.+) would no longer count as home$/.exec(e.message);
  if (own) return t('err.own address', { ip: own[1] });
  const net = /^not a network: (.+)$/.exec(e.message);
  if (net) return t('err.not a network', { net: net[1] });
  const range = /^(\w+) must be between (\d+) and (\d+)$/.exec(e.message);
  if (range) return t('err.range', { low: range[2], high: range[3] });
  return e.message;
};

function formatDate(iso) {
  if (!iso) return '';
  const [y, m, d] = iso.split('-');
  if (LANG === 'de') return `${d}.${m}.${y}`;
  return LANG === 'en' ? iso : `${d}/${m}/${y}`;
}
const stamp = ts => ts ? new Date(ts * 1000).toLocaleString(LANG, { dateStyle: 'short', timeStyle: 'short' }) : '–';

// ----------------------------------------------------------------- theme

const THEMES = ['system', 'light', 'dark'];
function applyTheme(theme) {
  const dark = theme === 'dark' || (theme === 'system' && matchMedia('(prefers-color-scheme: dark)').matches);
  $('theme-dark').disabled = !dark;
  $('theme-light').disabled = dark;
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  $('btn-theme').textContent = { system: '◐', light: '☀', dark: '☾' }[theme];
}
let theme = store.get('theme', 'system');
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => applyTheme(theme));

// The colour of the family look (palette.css), chosen per account; '' keeps the app's own.
// Remembered in this browser as well, so the page opens in it before the account has answered.
const APP_ACCENT = '#a3e635';
const ACCENTS = [['sonne', '#ffd23f'], ['mandarine', '#ff8a3d'], ['koralle', '#ff6b5b'], ['lagune', '#3ddbb5'],
  ['himmel', '#5aaeff'], ['lavendel', '#a78bfa'], ['limette', '#a3e635'], ['salbei', '#8fc7a2'], ['sand', '#e3c58e'],
  ['schiefer', '#9aa8c7']];
let accent = store.get('accent', '');
if (accent) document.documentElement.dataset.accent = accent;    // before the page is drawn
function applyAccent(value) {
  accent = ACCENTS.some(([name]) => name === value) ? value : '';
  store.set('accent', accent);
  if (accent) document.documentElement.dataset.accent = accent; else delete document.documentElement.dataset.accent;
  document.querySelectorAll('#set-accent .lk-swatch').forEach(b => b.setAttribute('aria-checked', String(b.dataset.accent === accent)));
}
function swatch(name, colour, label, std) {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = std ? 'lk-swatch lk-swatch--std' : 'lk-swatch';
  b.setAttribute('role', 'radio');
  b.style.setProperty('--sw', colour);
  b.dataset.accent = name;
  if (std) b.textContent = label; else { b.title = label; b.setAttribute('aria-label', label); }
  return b;
}
function initAccent() {
  $('set-accent').replaceChildren(swatch('', APP_ACCENT, t('gen.accent.std'), true),
    ...ACCENTS.map(([name, colour]) => swatch(name, colour, t('accent.' + name))));
  $('set-accent').addEventListener('click', async ev => {
    const button = ev.target.closest('.lk-swatch');
    if (!button) return;
    applyAccent(button.dataset.accent);
    try { await api('me/prefs', { method: 'PUT', body: JSON.stringify({ accent }) }); } catch { /* stays in this browser */ }
  });
  applyAccent(accent);
}

// ----------------------------------------------------------------- views

async function showLogin() {
  Live.stop();
  $('view-app').hidden = true;
  $('view-login').hidden = false;
  let setup = { needed: false, home: true };
  try { setup = await (await fetch('api/setup')).json(); } catch { /* keep the sign-in */ }
  $('login-form').hidden = setup.needed;
  $('setup-form').hidden = !setup.needed;
  $('login-oidc').hidden = !setup.provider;
  if (setup.provider) $('login-oidc-btn').textContent = t('login.oidc', { name: setup.provider });
  const reason = new URLSearchParams(location.search).get('oidc');
  if (reason) {
    history.replaceState(null, '', location.pathname + location.hash);
    $('login-error').textContent = t('login.oidc.' + reason, { name: setup.provider || 'Pocket ID' });
    $('login-error').hidden = false;
  }
  if (setup.needed && !setup.home) {
    $('setup-error').textContent = t('setup.outside');
    $('setup-error').hidden = false;
  }
  $(setup.needed ? 'setup-user' : 'login-user').focus();
}

async function showApp() {
  $('view-login').hidden = true;
  $('view-app').hidden = false;
  State.me = await api('me');
  passwordRule(State.me.min_password);
  // the colour belongs to the account as well: it wins over what this browser remembers
  if (typeof State.me.accent === 'string' && State.me.accent !== accent) applyAccent(State.me.accent);
  if (LANGS.includes(State.me.language) && State.me.language !== LANG) {
    store.set('lang', State.me.language);       // the account's language wins
    if (store.get('lang', null) === State.me.language) { location.reload(); return; }
  }
  document.querySelectorAll('.admin-only').forEach(el => { el.hidden = !State.me.is_admin; });
  State.canWrite = (State.me.write_areas || []).length > 0;
  await Promise.all([loadStatus(), Fk.start()]);
  route();
  loadUpdate();
  Live.start();
}

// ------------------------------------------------------------------ live

// The server says what a person changed (/api/events): another tab, another device, the API or MCP.
// MQTT traffic does not come this way – Fk polls topics and messages by sequence number anyway –,
// only what the polling cannot see: favorites, topics taken out of the tree, settings.
// Only the topic comes along; Fk.changed reloads what is shown, open forms stay as they are.
const Live = {
  src: null,
  pending: new Set(),
  timer: null,
  start() {
    if (!window.EventSource || (this.src && this.src.readyState !== EventSource.CLOSED)) return;
    this.src = new EventSource('api/events');
    this.src.addEventListener('change', ev => {
      let data;
      try { data = JSON.parse(ev.data); } catch { return; }
      if (data.origin === CLIENT_ID) return;       // this tab did it and shows it already
      data.topics.forEach(topic => this.pending.add(topic));
      this.later();
    });
    this.src.addEventListener('resync', () => {     // restart or long away: events got lost
      ['favorites', 'topics', 'settings'].forEach(topic => this.pending.add(topic));
      this.later();
    });
  },
  stop() {
    if (this.src) this.src.close();
    this.src = null;
  },
  later() {                                         // a burst of changes, one reload
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.apply(), 300);
  },
  async apply() {
    if (document.hidden || !State.me) return;       // caught up when the tab is shown again
    const topics = this.pending;
    this.pending = new Set();
    try { await Fk.changed(topics); } catch { /* the next change tries again */ }
  },
};
document.addEventListener('visibilitychange', () => { if (!document.hidden && Live.pending.size) Live.apply(); });

// a press held for a moment opens the menu on touch screens
function longPress(el, fn) {
  let timer = null;
  el.addEventListener('touchstart', ev => {
    const p = ev.touches[0];
    timer = setTimeout(() => { timer = null; fn(p.clientX, p.clientY); }, 550);
  }, { passive: true });
  for (const name of ['touchend', 'touchmove', 'touchcancel']) el.addEventListener(name, () => clearTimeout(timer), { passive: true });
}

function menu(x, y, entries) {
  const box = $('ctx-menu');
  box.innerHTML = '';
  for (const e of entries) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'ctx-item' + (e.danger ? ' is-danger' : '');
    b.textContent = e.label;
    b.addEventListener('click', () => { box.hidden = true; e.run(); });
    box.appendChild(b);
  }
  box.hidden = false;
  box.style.left = Math.min(x, innerWidth - box.offsetWidth - 8) + 'px';
  box.style.top = Math.min(y, innerHeight - box.offsetHeight - 8) + 'px';
  return true;
}
document.addEventListener('click', ev => { if (!ev.target.closest('#ctx-menu')) $('ctx-menu').hidden = true; });
document.addEventListener('keydown', ev => { if (ev.key === 'Escape') $('ctx-menu').hidden = true; });



// --------------------------------------------------------------- status

let statusTimer = null;
async function loadStatus() {
  clearTimeout(statusTimer);
  try {
    const s = await api('status');
    State.status = s;
    Fk.paintStatus(s);
    statusTimer = setTimeout(loadStatus, 60000);
  } catch { /* shown elsewhere */ }
}

// -------------------------------------------------------------- settings

const PANES = { allgemein: 'general', konto: 'account', benutzer: 'users', broker: 'brokers', aufbewahrung: 'retention',
  waechter: 'watch', ki: 'ai', sicherheit: 'security', verbindungen: 'connections', api: 'connections', system: 'system', ueber: 'about' };
const ADMIN_PANES = new Set(['users', 'brokers', 'retention', 'watch', 'ai', 'security', 'connections', 'system']);

function route() {
  if (!State.me) return;
  const m = location.hash.match(/^#\/einstellungen(?:\/([a-z]+))?/);
  $('settings').hidden = !m;
  Fk.route(m ? null : location.hash);
  if (!m) return;
  let pane = PANES[m[1]] || 'general';
  if (ADMIN_PANES.has(pane) && !State.me.is_admin) pane = 'general';
  $('acc-who').textContent = t('acc.who', { name: State.me.display_name || State.me.name });
  showPane(pane);
}

function showPane(pane) {
  document.querySelectorAll('.set-link').forEach(a => a.classList.toggle('is-active', a.dataset.pane === pane));
  document.querySelectorAll('.set-pane').forEach(p => { p.hidden = p.dataset.pane !== pane; });
  if (pane !== 'users') $('usr-form').hidden = true;
  if (pane === 'users') loadUsers();
  if (pane === 'account') loadAccountSecurity();
  if (pane === 'security') loadSecurity();
  if (pane === 'general') $('set-theme').value = theme;
  if (pane === 'connections') { Fk.loadConnections(); loadApiKey(); }
  if (pane === 'ai') Fk.loadAI();
  if (pane === 'about') loadAbout();
  if (pane === 'system') loadSystem();
  Fk.pane(pane);
  syncNeeds();
}

// ---- settings that save themselves (like CutStock): a change saves the whole form; text fields
// fire "change" only when they are left, so nothing half-typed goes out. Buttons stay for actions.
function initAutosave() {
  document.querySelectorAll('form[data-autosave]').forEach(form => {
    const run = debounce(() => form.requestSubmit(), 250);
    form.addEventListener('change', ev => {
      const el = ev.target;
      if (el.closest('[data-nosave]') || el.hasAttribute('data-nosave')) return;
      syncNeeds();
      const q = el.dataset.confirm;
      if (q && el.value.trim() !== (el.dataset.saved ?? el.defaultValue) && !confirm(t(q, { path: el.value.trim() || '–' }))) {
        el.value = el.dataset.saved ?? el.defaultValue;
        return;
      }
      if (q) el.dataset.saved = el.value.trim();
      run();
    });
    form.addEventListener('keydown', ev => {
      if (ev.key === 'Enter' && ev.target.matches('input:not([type=checkbox])')) { ev.preventDefault(); ev.target.blur(); }
    });
  });
}

// rows that depend on a switch are greyed out while it is off
function syncNeeds() {
  document.querySelectorAll('#settings [data-needs]').forEach(row => {
    const sw = $(row.dataset.needs);
    row.classList.toggle('is-disabled', !!sw && !sw.checked);
  });
}

async function loadAbout() {
  $('about-version').textContent = (await api('version')).version;
  if (State.me.is_admin) showUpdateCard(await loadUpdate());
}

// --------------------------------------------------------------- update check (version.worldgate.de)

function updDate(d) { return d ? new Date(d + 'T12:00').toLocaleDateString(LANG) : '–'; }

async function loadUpdate() {
  const btn = $('btn-update');
  btn.hidden = true;
  if (!State.me.is_admin) return null;
  let u;
  try { u = await api('update'); } catch { return null; }
  if (u.on && u.newer) {
    btn.textContent = t('upd.btn', { v: u.latest });
    btn.hidden = false;
    btn.onclick = () => openUpdateDialog(u);
  }
  return u;
}

function openUpdateDialog(u) {
  $('upd-dlg-title').textContent = t('upd.title', { v: u.latest });
  $('upd-dlg-intro').textContent = t('upd.intro', { cur: u.installed });
  $('upd-dlg-notes').textContent = u.notes || '–';
  const link = $('upd-dlg-link');
  link.hidden = !u.url;
  link.href = u.url || '#';
  $('upd-dlg').showModal();
}

function showUpdateCard(u) {
  if (!u) return;
  $('upd-on').checked = u.on;
  $('upd-on').disabled = u.locked;
  $('upd-check').disabled = !u.on;
  let state;
  if (u.locked) state = t('upd.f.locked');
  else if (!u.on) state = t('upd.state.off', { cur: u.installed });
  else if (u.newer) state = t('upd.state.new', { v: u.latest, cur: u.installed });
  else if (u.error) state = t('upd.state.err', { d: updDate(u.checked) });
  else if (u.checked) state = t('upd.state.ok', { cur: u.installed, d: updDate(u.checked) });
  else state = t('upd.state.never', { cur: u.installed });
  $('upd-state').textContent = state;
}

function bindUpdate() {
  $('upd-dlg-close').addEventListener('click', () => $('upd-dlg').close());
  $('upd-on').addEventListener('change', async () => {
    try {
      showUpdateCard(await api('update', { method: 'PUT', body: JSON.stringify({ on: $('upd-on').checked }) }));
      setMsg($('upd-msg'), t('sec.saved'), true);
      loadUpdate();
    } catch (e) { setMsg($('upd-msg'), errText(e), false); }
  });
  $('upd-check').addEventListener('click', async () => {
    try {
      showUpdateCard(await api('update/check', { method: 'POST' }));
      setMsg($('upd-msg'), t('upd.checked'), true);
      loadUpdate();
    } catch (e) { setMsg($('upd-msg'), errText(e), false); }
  });
}

function setMsg(el, text, ok) {
  el.textContent = text;
  el.className = 'form-msg ' + (ok ? 'is-ok' : 'is-error');
}


// --------------------------------------------------------------- system

async function loadSystem() {
  const s = await api('system/info');
  const mb = b => (b / 1048576).toFixed(b > 104857600 ? 0 : 1) + ' MB';
  const rows = [
    ['sys.version', s.version],
    ['Topics', s.topics],
    ['sys.i.rate', s.per_second],
    ['sys.i.stored', s.stored.toLocaleString(LANG) + (s.dropped ? ' ' + t('sys.i.dropped', { n: s.dropped }) : '')],
    ['sys.i.raw', t('sys.i.raw.v', { size: mb(s.sizes.raw), days: s.sizes.days }) + (s.sizes.oldest ? ' ' + t('sys.i.raw.from', { date: formatDate(s.sizes.oldest) }) : '')],
    ['sys.i.series', mb(s.sizes.series)],
    ['sys.i.state', mb(s.sizes.state)],
    ['sys.i.data', s.data],
  ];
  $('sys-info').innerHTML = rows.map(([k, v]) => `<dt>${esc(k.startsWith('sys.') ? t(k) : k)}</dt><dd>${esc(v)}</dd>`).join('');
}


let users = [];
let editingUser = null;   // null = new user, else name

async function loadUsers() {
  users = await api('users');
  const rows = $('usr-rows');
  rows.innerHTML = '';
  for (const u of users) {
    const tr = document.createElement('tr');
    tr.className = 'fd-table__row';
    const areas = u.is_admin ? t('usr.all')
      : (Object.entries(u.areas).map(([a, p]) => `${areaLabel(a)} (${t('perm.' + p)})`).join(', ') || t('usr.none'));
    tr.innerHTML =
      `<td class="fd-table__cell"><div class="doc-title">${esc(u.display_name || u.name)}</div><div class="doc-folder">${esc(u.name)}</div></td>` +
      `<td class="fd-table__cell"><span class="role-badge">${t(u.is_admin ? 'usr.adminrole' : 'usr.userrole')}</span></td>` +
      `<td class="fd-table__cell">${esc(areas)}</td>` +
      `<td class="fd-table__cell"><span class="mfa-badge${u.totp ? '' : ' is-off'}">${t(u.totp ? 'usr.mfa.on' : 'usr.mfa.off')}</span>${u.oidc ? ` <span class="mfa-badge">${t('usr.oidc')}</span>` : ''}</td>` +
      `<td class="fd-table__cell usr-actions">` +
      `<button class="fd-button fd-button--transparent" data-act="edit">${t('btn.edit')}</button>` +
      (u.name === State.me.name ? '' : `<button class="fd-button fd-button--transparent fd-button--negative" data-act="del">${t('btn.delete')}</button>`) +
      `</td>`;
    tr.querySelector('[data-act="edit"]').addEventListener('click', () => editUser(u));
    tr.querySelector('[data-act="del"]')?.addEventListener('click', () => deleteUser(u));
    rows.appendChild(tr);
  }
}

function editUser(u) {
  editingUser = u ? u.name : null;
  const form = $('usr-form');
  form.hidden = false;
  $('usr-msg').textContent = '';
  $('usr-form-title').textContent = u ? t('usr.edit', { name: u.name }) : t('usr.new');
  $('usr-name').value = u ? u.name : '';
  $('usr-name').disabled = !!u;
  $('usr-display').value = u ? u.display_name : '';
  $('usr-pass').value = '';
  $('usr-pass').required = !u;
  $('usr-pass').placeholder = u ? t('usr.pass.keep') : '';
  $('usr-admin').checked = u ? u.is_admin : false;
  $('usr-signout').checked = false;
  $('usr-reset-totp').checked = false;
  document.querySelectorAll('.usr-existing').forEach(el => { el.hidden = !u; });
  document.querySelectorAll('.usr-mfa-reset').forEach(el => { el.hidden = !(u && u.totp); });
  const box = $('usr-areas');
  box.innerHTML = '';
  for (const area of State.areas) {
    const label = document.createElement('span');
    label.innerHTML = `<span class="area-dot" style="--dot:${areaColor(area.name)}"></span> ${esc(areaLabel(area.name))}`;
    const select = document.createElement('select');
    select.dataset.area = area.name;
    for (const p of ['none', 'read', 'write']) {
      const opt = document.createElement('option');
      opt.value = p;
      opt.textContent = t('perm.' + p);
      select.appendChild(opt);
    }
    select.value = (u && u.areas[area.name]) || 'none';
    box.append(label, select);
  }
  syncAdminAreas();
  (u ? $('usr-display') : $('usr-name')).focus();
}

function syncAdminAreas() {
  const admin = $('usr-admin').checked;
  $('usr-areas').querySelectorAll('select').forEach(s => { s.disabled = admin; });
}

async function saveUser(ev) {
  ev.preventDefault();
  const areas = {};
  $('usr-areas').querySelectorAll('select').forEach(s => { if (s.value !== 'none') areas[s.dataset.area] = s.value; });
  const body = {
    display_name: $('usr-display').value,
    is_admin: $('usr-admin').checked,
    areas,
  };
  if ($('usr-pass').value) body.password = $('usr-pass').value;
  try {
    if (editingUser) {
      if ($('usr-signout').checked) body.sign_out = true;
      if ($('usr-reset-totp').checked) body.reset_totp = true;
      await api('users/' + encodeURIComponent(editingUser), { method: 'PATCH', body: JSON.stringify(body) });
    } else {
      body.name = $('usr-name').value.trim().toLowerCase();
      await api('users', { method: 'POST', body: JSON.stringify(body) });
    }
    $('usr-form').hidden = true;
    await loadUsers();
  } catch (e) {
    setMsg($('usr-msg'), errText(e), false);
  }
}

async function deleteUser(u) {
  if (!confirm(t('usr.delete.q', { name: u.name }))) return;
  try {
    await api('users/' + encodeURIComponent(u.name), { method: 'DELETE' });
    await loadUsers();
  } catch (e) {
    alert(errText(e));
  }
}

// ------------------------------------------------- second factor, devices

const fmtTime = ts => new Date(ts * 1000).toLocaleString(LANG, { dateStyle: 'short', timeStyle: 'short' });

function mfaView(mode) {
  // mode: 'off' | 'setup' | 'codes' | 'on'
  $('mfa-start').hidden = mode !== 'off';
  $('mfa-setup').hidden = mode !== 'setup';
  $('mfa-codes').hidden = mode !== 'codes';
  $('mfa-on').hidden = mode !== 'on';
  document.querySelectorAll('#mfa-card .form-msg').forEach(el => { el.textContent = ''; });
}

async function loadAccountSecurity() {
  if (State.me.name === 'api') { $('mfa-card').hidden = true; return; }
  if (!$('mfa-codes').hidden || !$('mfa-setup').hidden) { loadSessions(); return; }   // mid-setup: keep it
  State.me = await api('me');
  passwordRule(State.me.min_password);
  $('mfa-state').textContent = State.me.totp
    ? t('mfa.state.on', { n: State.me.recovery_left }) : t('mfa.state.off');
  mfaView(State.me.totp ? 'on' : 'off');
  loadSessions();
}

async function loadSessions() {
  const list = await api('me/sessions');
  const rows = $('ses-rows');
  rows.innerHTML = '';
  for (const s of list) {
    const tr = document.createElement('tr');
    tr.className = 'fd-table__row';
    const where = [s.external ? t('ses.out') : t('ses.in'), s.ip, s.mfa ? t('ses.mfa') : ''].filter(Boolean).join(' · ');
    tr.innerHTML =
      `<td class="fd-table__cell"><div class="doc-title">${esc(s.device)}${s.current ? ` <span class="mfa-badge">${t('ses.this')}</span>` : ''}</div>` +
      `<div class="doc-folder">${esc(where)}</div></td>` +
      `<td class="fd-table__cell"><div class="doc-folder">${esc(t('ses.seen', { time: fmtTime(s.last_seen) }))}</div>` +
      `<div class="doc-folder">${esc(t('ses.since', { time: fmtTime(s.created) }))}</div></td>` +
      `<td class="fd-table__cell ses-act">` +
      (s.current ? '' : `<button class="fd-button fd-button--transparent" type="button">${t('ses.end')}</button>`) + `</td>`;
    tr.title = s.agent;
    tr.querySelector('button')?.addEventListener('click', async () => {
      await api('me/sessions/' + encodeURIComponent(s.id), { method: 'DELETE' });
      loadSessions();
    });
    rows.appendChild(tr);
  }
  $('ses-others').hidden = list.length < 2;
}

function showRecoveryCodes(codes) {
  $('mfa-code-list').textContent = codes.join('\n');
  mfaView('codes');
}

function initAccountSecurity() {
  $('mfa-start').addEventListener('submit', async ev => {
    ev.preventDefault();
    try {
      const r = await api('me/totp/setup', { method: 'POST', body: JSON.stringify({ password: $('mfa-pass').value }) });
      $('mfa-pass').value = '';
      $('mfa-qr').src = r.qr;
      $('mfa-secret').textContent = r.secret;
      mfaView('setup');
      $('mfa-code').value = '';
      $('mfa-code').focus();
    } catch (e) { setMsg($('mfa-msg-start'), errText(e), false); }
  });
  $('mfa-abort').addEventListener('click', () => { mfaView('off'); });
  $('mfa-confirm').addEventListener('submit', async ev => {
    ev.preventDefault();
    try {
      const r = await api('me/totp/enable', { method: 'POST', body: JSON.stringify({ code: $('mfa-code').value }) });
      showRecoveryCodes(r.recovery_codes);
    } catch (e) { setMsg($('mfa-msg-confirm'), errText(e), false); }
  });
  $('mfa-copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('mfa-code-list').textContent); toast(esc(t('mfa.copied')), null, 2500); }
    catch { /* select-all on the list still works */ }
  });
  $('mfa-done').addEventListener('click', () => { $('mfa-codes').hidden = true; loadAccountSecurity(); });
  $('mfa-renew').addEventListener('submit', async ev => {
    ev.preventDefault();
    try {
      const r = await api('me/totp/recovery', { method: 'POST', body: JSON.stringify({ code: $('mfa-renew-code').value }) });
      $('mfa-renew-code').value = '';
      showRecoveryCodes(r.recovery_codes);
    } catch (e) { setMsg($('mfa-msg-renew'), errText(e), false); }
  });
  $('mfa-off-form').addEventListener('submit', async ev => {
    ev.preventDefault();
    if (!confirm(t('mfa.off.q'))) return;
    try {
      await api('me/totp/disable', { method: 'POST',
        body: JSON.stringify({ password: $('mfa-off-pass').value, code: $('mfa-off-code').value }) });
      $('mfa-off-pass').value = ''; $('mfa-off-code').value = '';
      toast(esc(t('mfa.off.ok')), null, 4000);
      loadAccountSecurity();
    } catch (e) { setMsg($('mfa-msg-off'), errText(e), false); }
  });
  $('ses-others').addEventListener('click', async () => {
    const r = await api('me/sessions/others', { method: 'POST' });
    toast(esc(t('ses.ended', { n: r.signed_out })), null, 4000);
    loadSessions();
  });
}

// ---------------------------------------------------------------- security

let security = null;

async function loadSecurity() {
  security = await api('security');
  $('sec-where').textContent = t(State.me.external ? 'sec.where.out' : 'sec.where.in');
  $('sec-nets').value = security.internal_networks;
  $('sec-nets').placeholder = security.networks_default;
  $('sec-nets-here').textContent = t('sec.nets.here', { ip: security.client_ip, where: t(State.me.external ? 'sec.nets.out' : 'sec.nets.in') });
  $('sec-ext').checked = security.require_2fa_external;
  $('sec-int').checked = security.require_2fa_internal;
  $('sec-min').value = security.min_password;
  passwordRule(security.min_password);
  $('sec-url').value = security.ntfy_url;
  $('sec-token').value = '';
  $('sec-token').placeholder = security.has_ntfy_token ? t('sec.token.set') : 'tk_…';
  $('sec-clear-token').hidden = !security.has_ntfy_token;
  $('sec-n-ext').checked = security.notify_external_login;
  $('sec-n-lock').checked = security.notify_lockout;
  $('sec-n-2fa').checked = security.notify_2fa_changes;
  $('oidc-on').checked = security.oidc_enabled;
  $('oidc-issuer').value = security.oidc_issuer;
  $('oidc-client').value = security.oidc_client_id;
  $('oidc-secret').value = '';
  $('oidc-secret').placeholder = security.has_oidc_secret ? t('sec.token.set') : '';
  $('oidc-clear-secret').hidden = !security.has_oidc_secret;
  $('oidc-callback').value = security.oidc_callback;
  $('oidc-name').value = security.oidc_name;
  $('oidc-create').checked = security.oidc_auto_create;
  $('oidc-linked').textContent = security.oidc_linked.length
    ? t('oidc.linked', { names: security.oidc_linked.join(', ') }) : t('oidc.linked.none');
  $('oidc-msg').textContent = '';
  const without = security.without_2fa;
  $('sec-without').hidden = !without.length;
  $('sec-without').textContent = t('sec.without', { names: without.join(', ') });
  $('sec-msg').textContent = '';
}

async function saveSecurity(extra = {}) {
  const body = {
    internal_networks: $('sec-nets').value.trim(),
    require_2fa_external: $('sec-ext').checked,
    require_2fa_internal: $('sec-int').checked,
    min_password: Number($('sec-min').value),
    ntfy_url: $('sec-url').value.trim(),
    notify_external_login: $('sec-n-ext').checked,
    notify_lockout: $('sec-n-lock').checked,
    notify_2fa_changes: $('sec-n-2fa').checked,
    oidc_enabled: $('oidc-on').checked,
    oidc_issuer: $('oidc-issuer').value.trim(),
    oidc_client_id: $('oidc-client').value.trim(),
    oidc_name: $('oidc-name').value.trim() || 'Pocket ID',
    oidc_auto_create: $('oidc-create').checked,
    ...extra,
  };
  if ($('sec-token').value.trim()) body.ntfy_token = $('sec-token').value.trim();
  if ($('oidc-secret').value.trim()) body.oidc_client_secret = $('oidc-secret').value.trim();
  await api('security', { method: 'PUT', body: JSON.stringify(body) });
  await loadSecurity();
}

function initSecurity() {
  $('sec-form').addEventListener('submit', async ev => {
    ev.preventDefault();
    try { await saveSecurity(); setMsg($('sec-msg'), t('sec.saved'), true); }
    catch (e) {
      // say it where it happened; a refused switch goes back to how it is saved
      const box = /provider/.test(e.message) ? $('oidc-msg') : $('sec-msg');
      if (/provider/.test(e.message)) $('oidc-on').checked = security.oidc_enabled;
      setMsg(box, errText(e), false);
    }
  });
  $('sec-clear-token').addEventListener('click', async () => {
    try { await saveSecurity({ clear_ntfy_token: true }); } catch (e) { setMsg($('sec-msg'), errText(e), false); }
  });
  $('oidc-clear-secret').addEventListener('click', async () => {
    try { await saveSecurity({ clear_oidc_secret: true, oidc_enabled: false }); } catch (e) { setMsg($('oidc-msg'), errText(e), false); }
  });
  $('oidc-copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('oidc-callback').value); setMsg($('oidc-msg'), t('oidc.copied'), true); }
    catch { $('oidc-callback').select(); }
  });
  $('oidc-test').addEventListener('click', async () => {
    try {
      const r = await api('security/oidc/test', { method: 'POST' });
      setMsg($('oidc-msg'), t('oidc.test.ok', { issuer: r.issuer }), true);
    } catch (e) { setMsg($('oidc-msg'), errText(e), false); }
  });
  $('sec-test').addEventListener('click', async () => {
    try {
      await saveSecurity();
      await api('security/test', { method: 'POST' });
      setMsg($('sec-msg'), t('sec.test.ok'), true);
    } catch (e) { setMsg($('sec-msg'), errText(e), false); }
  });
}

function showFreshKey(name, token) {
  $('api-fresh').hidden = !token;
  $('api-key').value = token || '';
  $('api-example').textContent = `curl -H "Authorization: Bearer ${token || '…'}" \\\n     "${location.origin}/api/topics?broker=haus"`;
  if (token) $('api-key').select();
}

const shortTime = iso => iso ? new Date(iso).toLocaleString(LANG, { dateStyle: 'short', timeStyle: 'short' }) : '–';

async function loadApiKey() {
  $('api-guide').href = 'api/docs';
  showFreshKey('', '');
  $('api-msg').textContent = '';
  const keys = await api('security/api-keys');
  $('api-none').hidden = keys.length > 0;
  const rows = $('api-rows');
  rows.innerHTML = '';
  for (const k of keys) {
    const tr = document.createElement('tr');
    tr.className = 'fd-table__row';
    tr.innerHTML =
      `<td class="fd-table__cell"><b>${esc(k.name)}</b> <span class="field-hint">…${esc(k.hint)}</span></td>` +
      `<td class="fd-table__cell"><select class="fd-input api-right-sel">` +
      `<option value="write"${k.right === 'write' ? ' selected' : ''}>${esc(t('api.right.write'))}</option>` +
      `<option value="read"${k.right === 'read' ? ' selected' : ''}>${esc(t('api.right.read'))}</option></select></td>` +
      `<td class="fd-table__cell">${esc(shortTime(k.made))}</td>` +
      `<td class="fd-table__cell">${esc(k.last ? shortTime(k.last) : t('api.never'))}</td>` +
      `<td class="fd-table__cell api-actions"><button type="button" class="fd-button fd-button--transparent" data-k="renew">${esc(t('api.renew'))}</button>` +
      `<button type="button" class="fd-button fd-button--transparent fd-button--negative" data-k="del">${esc(t('api.del'))}</button></td>`;
    tr.querySelector('.api-right-sel').addEventListener('change', async ev => {
      try {
        await api('security/api-keys/' + k.id, { method: 'PATCH', body: JSON.stringify({ right: ev.target.value }) });
        setMsg($('api-msg'), t('api.saved', { name: k.name }), true);
      } catch (e) { setMsg($('api-msg'), errText(e), false); }
    });
    tr.querySelector('[data-k="renew"]').addEventListener('click', async () => {
      if (!confirm(t('api.renew.q', { name: k.name }))) return;
      const r = await api(`security/api-keys/${k.id}/renew`, { method: 'POST' });
      await loadApiKey();
      showFreshKey(r.name, r.token);
    });
    tr.querySelector('[data-k="del"]').addEventListener('click', async () => {
      if (!confirm(t('api.del.q2', { name: k.name }))) return;
      await api('security/api-keys/' + k.id, { method: 'DELETE' });
      loadApiKey();
    });
    rows.appendChild(tr);
  }
}

function initApiKey() {
  $('api-copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('api-key').value); toast(esc(t('api.copied')), null, 2500); }
    catch { $('api-key').select(); }
  });
  const add = async () => {
    const name = $('api-name').value.trim();
    if (!name) { $('api-name').focus(); return; }
    try {
      const r = await api('security/api-keys', { method: 'POST', body: JSON.stringify({ name, right: $('api-right').value }) });
      $('api-name').value = '';
      await loadApiKey();
      showFreshKey(r.name, r.token);
    } catch (e) { setMsg($('api-msg'), errText(e), false); }
  };
  $('api-add').addEventListener('click', add);
  $('api-name').addEventListener('keydown', ev => { if (ev.key === 'Enter') { ev.preventDefault(); add(); } });
}


function toast(html, action, ms = 8000) {
  const box = $('toast');
  clearTimeout(box._timer);
  box.innerHTML = `<span>${html}</span>`;
  if (action) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'fd-button fd-button--transparent toast__action';
    b.textContent = action.label;
    b.addEventListener('click', () => { box.hidden = true; action.run(); });
    box.appendChild(b);
  }
  const x = document.createElement('button');
  x.type = 'button';
  x.className = 'fd-button fd-button--transparent toast__close';
  x.textContent = '✕';
  x.addEventListener('click', () => { box.hidden = true; });
  box.appendChild(x);
  box.hidden = false;
  box._timer = setTimeout(() => { box.hidden = true; }, ms);
}


// ------------------------------------------------- a small dialog that asks

// fields: [{key, label, value, placeholder, options: [{value, label}]}], or {key, label, type: 'checkbox', value}
// for a box to tick (true/false); resolves to the values, or null
function ask({ title, text = '', ok, fields = [], run }) {
  const dlg = $('ask-dlg');
  $('ask-title').textContent = title;
  $('ask-text').textContent = text;
  $('ask-text').hidden = !text;
  $('ask-ok').textContent = ok;
  $('ask-error').hidden = true;
  const box = $('ask-fields');
  box.innerHTML = '';
  box.hidden = !fields.length;
  for (const f of fields) {
    const label = document.createElement('label');
    label.className = 'fd-form-label';
    label.htmlFor = 'askf-' + f.key;
    label.textContent = f.label;
    let input;
    if (f.type === 'checkbox') {
      input = document.createElement('input');
      input.type = 'checkbox';
      input.id = 'askf-' + f.key;
      input.checked = !!f.value;
      label.className = 'toolbar__check ask-check';
      label.prepend(input);
      box.append(label);
      continue;
    }
    if (f.options) {
      input = document.createElement('select');
      f.options.forEach(o => input.add(new Option(o.label, o.value)));
    } else {
      input = document.createElement('input');
      input.autocomplete = 'off';
      if (f.placeholder) input.placeholder = f.placeholder;
      if (f.list) input.setAttribute('list', f.list);
    }
    input.className = 'fd-input';
    input.id = 'askf-' + f.key;
    input.value = f.value ?? '';
    box.append(label, input);
  }
  return new Promise(resolve => {
    const form = $('ask-form');
    const finish = value => {
      form.onsubmit = null;
      dlg.onclose = null;
      $('ask-cancel').onclick = null;
      if (dlg.open) dlg.close();
      resolve(value);
    };
    form.onsubmit = async ev => {
      ev.preventDefault();
      const values = Object.fromEntries(fields.map(f => {
        const input = $('askf-' + f.key);
        return [f.key, f.type === 'checkbox' ? input.checked : input.value.trim()];
      }));
      if (!run) return finish(values);
      $('ask-ok').disabled = true;
      try {
        finish(await run(values));
      } catch (e) {            // the dialog stays open, so the entry can be corrected
        $('ask-error').textContent = errText(e);
        $('ask-error').hidden = false;
      } finally { $('ask-ok').disabled = false; }
    };
    $('ask-cancel').onclick = () => finish(null);
    dlg.onclose = () => finish(null);
    dlg.showModal();
    const first = box.querySelector('input, select');
    if (first) { first.focus(); if (first.select) first.select(); } else $('ask-ok').focus();
  });
}


// ----------------------------------------------------------------- wire

function debounce(fn, ms) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), ms); };
}

document.addEventListener('DOMContentLoaded', async () => {
  applyI18n();
  applyTheme(theme);
  initAccent();
  Fk.init();

  $('set-theme').addEventListener('change', () => {
    theme = $('set-theme').value;
    store.set('theme', theme);
    applyTheme(theme);
  });
  $('btn-theme').addEventListener('click', () => {
    theme = THEMES[(THEMES.indexOf(theme) + 1) % THEMES.length];
    store.set('theme', theme);
    $('set-theme').value = theme;
    applyTheme(theme);
  });

  $('login-form').addEventListener('submit', async ev => {
    ev.preventDefault();
    const error = $('login-error');
    error.hidden = true;
    const body = { username: $('login-user').value.trim(), password: $('login-pass').value };
    const code = $('login-code').value.trim();
    if (!$('login-code-box').hidden && code) body.code = code;
    const res = await fetch('api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      let detail = '';
      try { detail = (await res.json()).detail || ''; } catch { /* keep */ }
      if (detail.code) detail = detail.code;
      const msg = {
        'damaged file': 'err.damaged file', 'code required': 'login.need.code', 'invalid code': 'login.bad.code',
        'second factor required outside': 'login.need.2fa', 'locked': 'login.locked',
      }[detail] || 'login.error';
      if (detail === 'code required' || detail === 'invalid code') {
        $('login-code-box').hidden = false;
        $('login-code').value = '';
        $('login-code').focus();
      }
      error.textContent = t(msg, { s: res.headers.get('Retry-After') || '60' });
      error.hidden = false;
      return;
    }
    $('login-pass').value = '';
    $('login-code').value = '';
    $('login-code-box').hidden = true;
    showApp();
  });

  $('setup-form').addEventListener('submit', async ev => {
    ev.preventDefault();
    const error = $('setup-error');
    error.hidden = true;
    if ($('setup-pass').value !== $('setup-pass2').value) {
      error.textContent = t('setup.mismatch');
      error.hidden = false;
      return;
    }
    const res = await fetch('api/setup', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: $('setup-user').value.trim(), display_name: $('setup-name').value.trim(),
                             password: $('setup-pass').value }),
    });
    if (!res.ok) {
      let detail = '';
      try { detail = (await res.json()).detail || ''; } catch { /* keep */ }
      error.textContent = detail.startsWith('password too short') ? t('setup.short')
        : detail === 'invalid user name' ? t('setup.badname')
        : detail === 'first setup only from the home network' ? t('setup.outside')
        : detail === 'already set up' ? t('setup.done') : detail || t('login.error');
      error.hidden = false;
      if (detail === 'already set up') setTimeout(showLogin, 1500);
      return;
    }
    $('setup-pass').value = $('setup-pass2').value = '';
    showApp();
  });


  $('acc-logout').addEventListener('click', () => $('btn-logout').click());
  $('btn-logout').addEventListener('click', async () => {
    await fetch('api/logout', { method: 'POST' });
    showLogin();
  });

  window.addEventListener('hashchange', route);
  $('usr-new').addEventListener('click', () => editUser(null));
  $('usr-cancel').addEventListener('click', () => { $('usr-form').hidden = true; });
  $('usr-form').addEventListener('submit', saveUser);
  $('usr-admin').addEventListener('change', syncAdminAreas);
  $('pw-form').addEventListener('submit', async ev => {
    ev.preventDefault();
    try {
      const r = await api('me/password', { method: 'POST', body: JSON.stringify({ old: $('pw-old').value, new: $('pw-new').value }) });
      $('pw-old').value = ''; $('pw-new').value = '';
      setMsg($('pw-msg'), r.signed_out ? t('acc.ok.out', { n: r.signed_out }) : t('acc.ok'), true);
      if (r.signed_out) loadSessions();
    } catch (e) {
      setMsg($('pw-msg'), errText(e), false);
    }
  });
  $('acc-lang').value = LANG;
  $('acc-lang').addEventListener('change', async () => {
    const language = $('acc-lang').value;
    try { await api('me/prefs', { method: 'PUT', body: JSON.stringify({ language }) }); } catch { /* keep local */ }
    store.set('lang', language);
    location.reload();
  });
  initAccountSecurity();
  initSecurity();
  initAutosave();
  initApiKey();
  bindUpdate();
  document.addEventListener('keydown', ev => {
    if (ev.key !== 'Escape' || document.querySelector('dialog[open]')) return;
    if (!$('settings').hidden) location.hash = '#/';
  });

  // back from the provider, waiting for the password: also for somebody signed in already
  if (new URLSearchParams(location.search).get('oidc') === 'confirm') { showLogin(); return; }
  try {
    await api('me');
    await showApp();
  } catch {
    showLogin();
  }
});
