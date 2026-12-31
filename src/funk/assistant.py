"""The AI in the app: answers questions about what is going on, and explains a message.

Optional, like in the other apps of the family: without an AI everything else works. What goes to
the provider is only what the question needs – the last values of the topics, or the messages of a
few minutes around a moment – cut to a fixed size.
"""

from __future__ import annotations

import re
import time
from datetime import datetime

from fundament.ai import AIError, AIService

from .devices import build, judge
from .hub import Hub, text_of

MAX_CONTEXT = 28000          # characters of context sent along
SYSTEM = (
    "Du bist der Helfer in Funk!, einem Programm, das MQTT-Nachrichten eines Smart Homes mitliest "
    "(Zigbee2MQTT, Frigate, Home Assistant, Rauchmelder und andere). Du bekommst einen Ausschnitt: die "
    "Geräte mit ihren Werten und Auffälligkeiten, die letzten Werte der Topics und, wenn nach einem Zeitpunkt "
    "gefragt wird, die Nachrichten rund um diesen Zeitpunkt. Antworte auf {language}, knapp und sachlich{du}. "
    "Nenne die Topics, auf die du dich stützt, wörtlich in `Backticks`. Wenn der Ausschnitt die "
    "Frage nicht beantwortet, sag das und schlage vor, wo man nachsehen könnte. Erfinde keine Werte."
)
LANGUAGE_NAMES = {"de": "Deutsch", "en": "Englisch", "fr": "Französisch", "it": "Italienisch"}


def system_prompt(language: str = "de") -> str:
    """The instructions, with the language of the answer (German when unknown)."""
    language = language if language in LANGUAGE_NAMES else "de"
    return SYSTEM.format(language=LANGUAGE_NAMES[language], du=", im Du" if language == "de" else "")


def _clock(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%d.%m. %H:%M:%S")


def _ago(seconds: float) -> str:
    if seconds < 90:
        return f"{int(seconds)} s"
    if seconds < 5400:
        return f"{int(seconds // 60)} min"
    if seconds < 172800:
        return f"{seconds / 3600:.0f} h"
    return f"{seconds / 86400:.0f} d"


TIME_RE = re.compile(r"\b(\d{1,2})[:.](\d{2})(?::(\d{2}))?\s*(?:uhr)?\b", re.I)


def guess_moment(question: str, now: float | None = None) -> float | None:
    """'um 03:25', 'gestern 7:10' → a timestamp; None when the question names no time."""
    m = TIME_RE.search(question)
    if not m:
        return None
    h, mi, s = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    if h > 23 or mi > 59:
        return None
    now = now or time.time()
    day = datetime.fromtimestamp(now)
    moment = day.replace(hour=h, minute=mi, second=s, microsecond=0).timestamp()
    if any(w in question.lower() for w in ("gestern", "yesterday", "hier", "ieri")):
        moment -= 86400
    elif moment > now + 60:
        moment -= 86400          # a time later than now means the last time it was that time
    return moment


class Assistant:
    def __init__(self, ai: AIService, hub: Hub, storage, watch_config):
        self.ai = ai
        self.hub = hub
        self.storage = storage
        self.watch_config = watch_config          # callable → WatchConfig

    def _devices_block(self, brokers: list[str]) -> str:
        devices = judge(build(self.hub, brokers), self.watch_config())
        now = time.time()
        lines = []
        for d in devices[:250]:
            vals = ", ".join(f"{k}={v}" for k, v in list(d.values.items())[:8])
            probs = "; ".join(p["text"] for p in d.problems)
            lines.append(f"- {d.name} [{d.source}, {d.broker}] zuletzt vor {_ago(now - d.ts) if d.ts else '?'}"
                         + (f" · {vals}" if vals else "") + (f" · AUFFÄLLIG: {probs}" if probs else ""))
        return "Geräte:\n" + "\n".join(lines)

    def _topics_block(self, brokers: list[str], question: str) -> str:
        now = time.time()
        words = [w.lower() for w in re.findall(r"[\wäöüß]{4,}", question)]
        states = [s for s in self.hub.snapshot() if s.broker in brokers and not s.topic.startswith("$SYS")]

        def score(s) -> tuple:
            hit = any(w in s.topic.lower() for w in words)
            return (not hit, -s.ts)

        lines = [f"{s.broker}:{s.topic} = {text_of(s.payload, 160)} (vor {_ago(now - s.ts)})"
                 for s in sorted(states, key=score)[:400]]
        return "Letzte Werte der Topics (passende zuerst):\n" + "\n".join(lines)

    def _window_block(self, brokers: list[str], moment: float, seconds: int) -> str:
        rows = self.storage.stream(moment - seconds, moment + seconds, limit=400, newest_first=False)
        rows = [r for r in rows if r["broker"] in brokers and not r["topic"].startswith("$SYS")]
        lines = [f"{datetime.fromtimestamp(r['ts']).strftime('%H:%M:%S.%f')[:-3]} {r['broker']}:{r['topic']} "
                 f"{text_of(r['payload'], 200)}" for r in rows]
        head = f"Nachrichten von {_clock(moment - seconds)} bis {_clock(moment + seconds)}:"
        return head + "\n" + ("\n".join(lines) if lines else "(keine gespeichert)")

    def ask(self, question: str, brokers: list[str], at: float | None = None, seconds: int = 300,
            language: str = "de") -> dict:
        question = question.strip()
        if not question:
            raise AIError("empty question")
        moment = at or guess_moment(question)
        blocks = [f"Jetzt ist {_clock(time.time())}. Broker: {', '.join(brokers)}."]
        if moment:
            blocks.append(self._window_block(brokers, moment, seconds))
        blocks.append(self._devices_block(brokers))
        blocks.append(self._topics_block(brokers, question))
        context = "\n\n".join(blocks)[:MAX_CONTEXT]
        done = self.ai.complete(system_prompt(language), f"{context}\n\nFrage: {question}", max_tokens=1500)
        topics = sorted(set(re.findall(r"`([^`\n]{2,200})`", done.text)))
        return {"answer": done.text.strip(), "topics": topics, "moment": moment, "model": done.model,
                "seconds": done.seconds}

    def explain(self, broker: str, topic: str, language: str = "de") -> dict:
        st = self.hub.get(broker, topic)
        if st is None:
            raise AIError("unknown topic")
        history = self.storage.history(broker, topic, limit=6)
        lines = [f"{_clock(h['ts'])}: {text_of(h['payload'], 600)}" for h in history]
        prompt = (f"Topic: {topic} (Broker {broker})\nZuletzt ({_clock(st.ts)}): {text_of(st.payload, 4000)}\n"
                  f"Retained: {'ja' if st.retain else 'nein'}, Nachrichten bisher: {st.count}, "
                  f"üblicher Abstand: {_ago(st.interval) if st.interval else 'unbekannt'}\n\n"
                  "Frühere Nachrichten:\n" + "\n".join(lines) +
                  "\n\nErkläre kurz: Was ist das für ein Topic, wer schickt es vermutlich, was bedeuten die Felder "
                  "und Werte, und ist etwas daran auffällig? Höchstens zehn Sätze oder eine kurze Liste.")
        done = self.ai.complete(system_prompt(language), prompt, max_tokens=1200)
        return {"answer": done.text.strip(), "model": done.model, "seconds": done.seconds}
