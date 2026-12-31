"""Configuration from environment variables."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from fundament.files import only_one_process
from fundament.oidc import OidcSettings


@dataclass(frozen=True)
class Settings:
    data: Path
    admin_user: str
    admin_password: str
    api_token: str
    secret: str
    mqtt_url: str = ""            # first start only: a broker as mqtt://user:pass@host:port
    internal_networks: str = ""   # comma-separated CIDR ranges that count as "at home"; empty = private ranges
    trusted_proxies: str = ""     # who may tell the client address (X-Forwarded-For); empty = private ranges
    max_upload_mb: int = 5        # largest request body in MB (FUNK_MAX_UPLOAD_MB)
    oidc: OidcSettings = OidcSettings()   # sign-in through Pocket ID & Co. (FUNK_OIDC_*), taken over once


def _load_secret(data: Path) -> str:
    """Session signing key: from env, else persisted in the data dir."""
    env = os.environ.get("FUNK_SECRET")
    if env:
        return env
    path = data / "secret.key"
    if path.exists():
        return path.read_text().strip()
    data.mkdir(parents=True, exist_ok=True)
    key = secrets.token_urlsafe(48)
    path.write_text(key)
    path.chmod(0o600)
    return key


def load_settings() -> Settings:
    data = Path(os.environ.get("FUNK_DATA", "./data")).resolve()
    data.mkdir(parents=True, exist_ok=True)
    only_one_process(data)          # first of all: a second process must not write anything here
    return Settings(
        data=data,
        admin_user=os.environ.get("FUNK_ADMIN_USER", "admin"),
        admin_password=os.environ.get("FUNK_ADMIN_PASSWORD", ""),
        api_token=os.environ.get("FUNK_API_TOKEN", ""),
        secret=_load_secret(data),
        mqtt_url=os.environ.get("FUNK_MQTT_URL", ""),
        internal_networks=os.environ.get("FUNK_INTERNAL_NETWORKS", ""),
        trusted_proxies=os.environ.get("FUNK_TRUSTED_PROXIES", ""),
        max_upload_mb=int(os.environ.get("FUNK_MAX_UPLOAD_MB", "5")),
        oidc=OidcSettings(
            issuer=os.environ.get("FUNK_OIDC_ISSUER", "").strip(),
            client_id=os.environ.get("FUNK_OIDC_CLIENT_ID", "").strip(),
            client_secret=os.environ.get("FUNK_OIDC_CLIENT_SECRET", "").strip(),
            name=os.environ.get("FUNK_OIDC_NAME", "").strip() or "Pocket ID",
            auto_create=os.environ.get("FUNK_OIDC_AUTO_CREATE", "true").strip().lower() not in ("0", "false", "no", "off"),
        ),
    )
