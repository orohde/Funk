"""Answers of the AI and messages of the watch follow the chosen language."""

from funk.assistant import guess_moment, system_prompt
from funk.security import Notifier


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
    en, de = Notifier(_Store("en")), Notifier(_Store("de"))
    assert en.problem({"kind": "battery", "text": "Akku 12 %", "value": 12}) == "battery 12 %"
    assert de.problem({"kind": "battery", "text": "Akku 12 %", "value": 12}) == "Akku 12 %"
    assert en.problem({"kind": "silent", "text": "still seit 3 Tagen", "quiet": 3 * 86400}) == "silent for 3 days"
    assert de.problem({"kind": "silent", "text": "", "quiet": 7200}) == "still seit 2 h"
    assert en.problem({"kind": "offline", "text": "offline"}) == "offline"
    assert en.text("prob.ok") == "back to normal"
