"""Who the app is and who is asking. The work itself is done in the shared package ``fundament``."""

from __future__ import annotations

from fundament.auth import Auth, User
from fundament.identity import App

# the prefix of new API keys has been this one from the start; changing it would help nobody
APP = App(name="Funk!", slug="funk", key_prefix="ank_")

auth = Auth(
    APP,
    # a reading key sees every broker, like an administrator, but may send to none
    read_areas=lambda request: [b.name for b in request.app.state.brokers.all()],
    # POST routes that only read: the MCP endpoint (it keeps reading keys from its sending tools itself)
    # and questions to the AI (a voice assistant asks with a reading key)
    reading_posts=("/api/mcp", "/api/ask", "/api/explain"),
)
current_user, require_admin = auth.current_user, auth.require_admin

__all__ = ["APP", "User", "auth", "current_user", "require_admin"]
