"""Backend runtime settings, read from environment variables set by the Electron main process."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

# The backend only ever listens on loopback (spec section 9.4). Not configurable on purpose.
HOST = "127.0.0.1"


class ConfigError(RuntimeError):
    """Raised when the backend is started without the settings it needs."""


@dataclass(frozen=True)
class Settings:
    token: str
    port: int = 8765
    allowed_origins: frozenset[str] = field(default_factory=frozenset)
    hello_timeout_s: float = 5.0

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        env = dict(os.environ if env is None else env)

        token = env.get("VED_TOKEN", "")
        if len(token) < 32:
            raise ConfigError("VED_TOKEN is missing or too short; start the backend from the app")

        try:
            port = int(env.get("VED_PORT", "8765"))
        except ValueError as e:
            raise ConfigError("VED_PORT must be an integer") from e
        if not 1 <= port <= 65535:
            raise ConfigError("VED_PORT must be between 1 and 65535")

        origins = frozenset(
            o.strip() for o in env.get("VED_ALLOWED_ORIGINS", "").split(",") if o.strip()
        )
        if not origins:
            raise ConfigError("VED_ALLOWED_ORIGINS must list the app's origin")

        return cls(token=token, port=port, allowed_origins=origins)
