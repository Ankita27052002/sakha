"""Provider table and API-key lookup (spec sections 10.1-10.3).

Free models get renamed and retired often; change model IDs here, nowhere else.
"""

from __future__ import annotations

import os

import keyring

from .client import Provider

KEYRING_SERVICE = "ved"

# name -> (base_url, model). Dict order is the default failover order.
PROVIDERS: dict[str, tuple[str, str]] = {
    "groq": ("https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai/",
        "gemini-flash-lite-latest",
    ),
    "openrouter": ("https://openrouter.ai/api/v1", "openrouter/free"),
}


def get_api_key(provider: str) -> str | None:
    """The user's BYOK key from the OS keychain; falls back to <PROVIDER>_API_KEY for dev."""
    return keyring.get_password(KEYRING_SERVICE, provider) or os.environ.get(
        f"{provider.upper()}_API_KEY"
    )


def configured_providers() -> list[Provider]:
    """Providers that have a key, in failover order."""
    return [
        Provider(name, url, model, key)
        for name, (url, model) in PROVIDERS.items()
        if (key := get_api_key(name))
    ]
