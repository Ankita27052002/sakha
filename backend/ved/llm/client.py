"""OpenAI-compatible chat client with ordered provider failover (spec section 10)."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass

import httpx
import openai
from openai.types.chat import ChatCompletionMessageParam

log = logging.getLogger("ved.llm")

# Errors that mean "this provider can't answer right now, try the next one".
# A bad or revoked BYOK key (401) is included so one broken key doesn't silence Ved.
_FAILOVER_ERRORS = (
    openai.RateLimitError,
    openai.APIConnectionError,  # includes APITimeoutError
    openai.InternalServerError,
    openai.AuthenticationError,
)


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    model: str
    api_key: str


class AllProvidersFailed(RuntimeError):
    """No provider produced a reply."""


class LLMClient:
    def __init__(
        self,
        providers: Sequence[Provider],
        *,
        timeout_s: float = 20.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        if not providers:
            raise ValueError("at least one provider is required")
        self._providers = [
            (
                p,
                openai.AsyncOpenAI(
                    base_url=p.base_url,
                    api_key=p.api_key,
                    timeout=timeout_s,
                    max_retries=0,  # failover is the retry strategy
                    http_client=http_client,
                ),
            )
            for p in providers
        ]

    async def stream(self, messages: list[ChatCompletionMessageParam]) -> AsyncIterator[str]:
        """Yield reply text as it arrives, trying providers in order.

        Failover only happens before the first token; a provider that fails mid-reply raises,
        because switching then would splice two different answers together.
        """
        for provider, client in self._providers:
            started = False
            try:
                stream = await client.chat.completions.create(
                    model=provider.model, messages=messages, stream=True
                )
                async for chunk in stream:
                    if chunk.choices and (text := chunk.choices[0].delta.content):
                        started = True
                        yield text
                return
            except _FAILOVER_ERRORS as e:
                if started:
                    raise
                log.warning("provider %s failed (%s), trying next", provider.name, type(e).__name__)
        raise AllProvidersFailed("all LLM providers failed")
