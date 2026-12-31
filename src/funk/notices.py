"""What the watchman says through ntfy, in the language of the notifications."""

from __future__ import annotations

from fundament.security import Notifier

TEXTS = {
    "de": {
        "watch.title": "{app}: {name}",
        "watch.body": "{text} ({broker})",
        "watch.ok.title": "{app}: {name} wieder in Ordnung",
        "watch.ok.body": "{text} ({broker})",
        "prob.offline": "offline", "prob.battery": "Akku {value} %", "prob.silent": "still seit {span}",
        "prob.ok": "wieder normal", "span.min": "{n} min", "span.h": "{n} h", "span.d": "{n} Tagen",
    },
    "en": {
        "watch.title": "{app}: {name}",
        "watch.body": "{text} ({broker})",
        "watch.ok.title": "{app}: {name} is fine again",
        "watch.ok.body": "{text} ({broker})",
        "prob.offline": "offline", "prob.battery": "battery {value} %", "prob.silent": "silent for {span}",
        "prob.ok": "back to normal", "span.min": "{n} min", "span.h": "{n} h", "span.d": "{n} days",
    },
    "fr": {
        "watch.title": "{app} : {name}",
        "watch.body": "{text} ({broker})",
        "watch.ok.title": "{app} : {name} fonctionne à nouveau",
        "watch.ok.body": "{text} ({broker})",
        "prob.offline": "hors ligne", "prob.battery": "batterie {value} %", "prob.silent": "silencieux depuis {span}",
        "prob.ok": "de nouveau normal", "span.min": "{n} min", "span.h": "{n} h", "span.d": "{n} jours",
    },
    "it": {
        "watch.title": "{app}: {name}",
        "watch.body": "{text} ({broker})",
        "watch.ok.title": "{app}: {name} di nuovo a posto",
        "watch.ok.body": "{text} ({broker})",
        "prob.offline": "offline", "prob.battery": "batteria {value} %", "prob.silent": "silenzioso da {span}",
        "prob.ok": "di nuovo normale", "span.min": "{n} min", "span.h": "{n} h", "span.d": "{n} giorni",
    },
}


def problem(notify: Notifier, p: dict) -> str:
    """A finding of the watchman in the language of the notifications."""
    if p["kind"] == "battery" and "value" in p:
        return notify.text("prob.battery", value=f"{p['value']:g}")
    if p["kind"] == "silent" and "quiet" in p:
        q = p["quiet"]
        span = (notify.text("span.min", n=int(q // 60)) if q < 3600 else
                notify.text("span.h", n=f"{q / 3600:.0f}") if q < 172800 else notify.text("span.d", n=f"{q / 86400:.0f}"))
        return notify.text("prob.silent", span=span)
    return notify.text("prob.offline") if p["kind"] == "offline" else p["text"]
