import pytest

from ved.llm import providers


@pytest.fixture
def keychain(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    store: dict[str, str] = {}
    monkeypatch.setattr(
        providers.keyring, "get_password", lambda service, name: store.get(f"{service}/{name}")
    )
    for name in providers.PROVIDERS:
        monkeypatch.delenv(f"{name.upper()}_API_KEY", raising=False)
    return store


def test_keychain_wins_over_env(keychain: dict[str, str], monkeypatch: pytest.MonkeyPatch) -> None:
    keychain["ved/groq"] = "from-keychain"
    monkeypatch.setenv("GROQ_API_KEY", "from-env")
    assert providers.get_api_key("groq") == "from-keychain"


def test_env_fallback(keychain: dict[str, str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "from-env")
    assert providers.get_api_key("gemini") == "from-env"
    assert providers.get_api_key("groq") is None


def test_only_providers_with_keys_in_order(
    keychain: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    keychain["ved/openrouter"] = "k1"
    monkeypatch.setenv("GROQ_API_KEY", "k2")
    assert [p.name for p in providers.configured_providers()] == ["groq", "openrouter"]


def test_no_keys_means_no_providers(keychain: dict[str, str]) -> None:
    assert providers.configured_providers() == []
