"""Answers of the AI and messages of the watch follow the chosen language."""

from fundament.security import Notifier

from funk.assistant import guess_moment, system_prompt
from funk.auth import APP
from funk.notices import TEXTS, problem


def test_ai_answers_in_the_users_language():
    assert "auf Deutsch" in system_prompt("de") and "im Du" in system_prompt("de")
    assert "auf Englisch" in system_prompt("en") and "im Du" not in system_prompt("en")
    assert "auf Italienisch" in system_prompt("it")
    assert "auf Deutsch" in system_prompt("xx")        # unknown → German


def test_yesterday_in_other_languages():
    now = 1_765_000_000.0
    assert guess_moment("what happened yesterday at 7:10", now) == guess_moment("was war gestern um 7:10", now)


class _Store:
    def __init__(self, language):
        self.language = language

    def load(self):
        return self


def test_watch_findings_in_the_language_of_the_notifications():
    en, de, fr, it = (Notifier(_Store(lang), APP, TEXTS) for lang in ("en", "de", "fr", "it"))
    assert problem(en, {"kind": "battery", "text": "Akku 12 %", "value": 12}) == "battery 12 %"
    assert problem(de, {"kind": "battery", "text": "Akku 12 %", "value": 12}) == "Akku 12 %"
    assert problem(en, {"kind": "silent", "text": "still seit 3 Tagen", "quiet": 3 * 86400}) == "silent for 3 days"
    assert problem(de, {"kind": "silent", "text": "", "quiet": 7200}) == "still seit 2 h"
    assert problem(en, {"kind": "offline", "text": "offline"}) == "offline"
    assert problem(fr, {"kind": "silent", "text": "", "quiet": 7200}) == "silencieux depuis 2 h"
    assert problem(it, {"kind": "battery", "text": "", "value": 12}) == "batteria 12 %"
    assert de.text("watch.title", name="Flur") == "Funk!: Flur"
    assert de.text("watch.ok.title", name="Flur") == "Funk!: Flur wieder in Ordnung"
    assert all(table.keys() == TEXTS["de"].keys() for table in TEXTS.values())
    assert en.text("prob.ok") == "back to normal"
