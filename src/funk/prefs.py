"""What follows an account from device to device: the shared settings and the pinned topics."""

from __future__ import annotations

import fundament.prefs

MAX_PINS = 200


class PrefsStore(fundament.prefs.PrefsStore):
    """``pins`` in the entry of a person: keys of the pinned topics ("broker|topic") in their order."""

    def pins(self, user: str) -> list[str]:
        return _pins(self.raw(user))

    def pin(self, user: str, key: str, on: bool) -> list[str]:
        with self.changing(user) as p:
            pins = [k for k in _pins(p) if k != key]
            if on:
                if len(pins) >= MAX_PINS:
                    raise ValueError("too many pins")
                pins.append(key)
            p["pins"] = pins
        return pins

    def set_pins(self, user: str, keys: list[str]) -> list[str]:
        """A new order: only keys that are pinned already count, the rest keeps its place at the end."""
        with self.changing(user) as p:
            have = _pins(p)
            first = [k for k in dict.fromkeys(keys) if k in have]
            p["pins"] = first + [k for k in have if k not in first]
        return p["pins"]


def _pins(p: dict) -> list[str]:
    pins = p.get("pins")
    return [str(k) for k in pins] if isinstance(pins, list) else []
