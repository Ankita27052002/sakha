import json
from collections.abc import AsyncIterator, Callable

import httpx
import openai
import pytest

from ved.llm import AllProvidersFailed, LLMClient, Provider

MESSAGES = [{"role": "user", "content": "hi"}]


def sse(*parts: str) -> bytes:
    chunks = [
        {"id": "c", "object": "chat.completion.chunk", "created": 0, "model": "m",
         "choices": [{"index": 0, "delta": {"content": p}, "finish_reason": None}]}
        for p in parts
    ]  # fmt: skip
    body = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n"
    return body.encode()


def ok(*parts: str) -> httpx.Response:
    return httpx.Response(200, content=sse(*parts), headers={"content-type": "text/event-stream"})


def make_client(routes: dict[str, Callable[[], httpx.Response]]) -> tuple[LLMClient, list[str]]:
    """routes maps provider host -> response factory. Returns the client and the hosts called."""
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        return routes[request.url.host]()

    providers = [Provider(h, f"https://{h}/v1", "model", "key") for h in routes]
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return LLMClient(providers, http_client=http), calls


async def collect(client: LLMClient) -> str:
    return "".join([t async for t in client.stream(MESSAGES)])


async def test_streams_from_first_provider() -> None:
    client, calls = make_client({"a": lambda: ok("Hey", ". ", "…I'm here."), "b": lambda: ok("x")})
    assert await collect(client) == "Hey. …I'm here."
    assert calls == ["a"]


def raise_connect() -> httpx.Response:
    raise httpx.ConnectError("down")


@pytest.mark.parametrize(
    "failure",
    [
        lambda: httpx.Response(429, json={"error": {"message": "rate limited"}}),
        lambda: httpx.Response(503, json={"error": {"message": "unavailable"}}),
        lambda: httpx.Response(401, json={"error": {"message": "bad key"}}),
        raise_connect,
    ],
    ids=["rate-limit", "server-error", "bad-key", "connection"],
)
async def test_fails_over_to_next_provider(failure: Callable[[], httpx.Response]) -> None:
    client, calls = make_client({"a": failure, "b": lambda: ok("from b")})
    assert await collect(client) == "from b"
    assert calls == ["a", "b"]


async def test_all_providers_failing_raises() -> None:
    fail = lambda: httpx.Response(429, json={"error": {"message": "x"}})  # noqa: E731
    client, _ = make_client({"a": fail, "b": fail})
    with pytest.raises(AllProvidersFailed):
        await collect(client)


async def test_client_errors_do_not_fail_over() -> None:
    client, calls = make_client(
        {"a": lambda: httpx.Response(400, json={"error": {"message": "bad request"}}),
         "b": lambda: ok("x")}
    )  # fmt: skip
    with pytest.raises(openai.BadRequestError):
        await collect(client)
    assert calls == ["a"]


async def test_mid_stream_failure_does_not_fail_over() -> None:
    def broken() -> httpx.Response:
        async def body() -> AsyncIterator[bytes]:
            yield sse("partial")[: -len(b"data: [DONE]\n\n")]
            raise httpx.ReadError("connection dropped")

        return httpx.Response(200, content=body(), headers={"content-type": "text/event-stream"})

    client, calls = make_client({"a": broken, "b": lambda: ok("x")})
    got: list[str] = []
    with pytest.raises(openai.APIConnectionError):
        async for t in client.stream(MESSAGES):
            got.append(t)
    assert got == ["partial"]
    assert calls == ["a"]


def test_requires_a_provider() -> None:
    with pytest.raises(ValueError):
        LLMClient([])
