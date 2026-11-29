import json

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from ved.config import ConfigError, Settings
from ved.server import CLOSE_BUSY, CLOSE_UNAUTHORIZED, create_app

TOKEN = "t" * 48
ORIGIN = "http://localhost:5173"


@pytest.fixture
def client() -> TestClient:
    settings = Settings(token=TOKEN, allowed_origins=frozenset({ORIGIN}), hello_timeout_s=1.0)
    return TestClient(create_app(settings))


def hello(token: str = TOKEN) -> str:
    return json.dumps(
        {"type": "hello", "id": "m1", "ts": 0, "data": {"token": token, "app_version": "0.1.0"}}
    )


def test_health(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"


def test_valid_hello_gets_greeting(client: TestClient) -> None:
    with client.websocket_connect("/ws", headers={"origin": ORIGIN}) as ws:
        ws.send_text(hello())
        msg = ws.receive_json()
        assert msg["type"] == "reply_chunk"
        assert "Hey" in msg["data"]["text"]
        assert set(msg) == {"type", "id", "ts", "data"}


def test_user_text_gets_reply(client: TestClient) -> None:
    with client.websocket_connect("/ws", headers={"origin": ORIGIN}) as ws:
        ws.send_text(hello())
        ws.receive_json()
        ws.send_text(json.dumps({"type": "user_text", "id": "m2", "ts": 0, "data": {"text": "hi"}}))
        msg = ws.receive_json()
        assert msg["type"] == "reply_chunk"
        assert msg["data"]["reply_to"] == "m2"


def test_malformed_message_returns_error(client: TestClient) -> None:
    with client.websocket_connect("/ws", headers={"origin": ORIGIN}) as ws:
        ws.send_text(hello())
        ws.receive_json()
        ws.send_text("{not json")
        assert ws.receive_json()["type"] == "error"


def test_wrong_token_is_rejected(client: TestClient) -> None:
    with client.websocket_connect("/ws", headers={"origin": ORIGIN}) as ws:
        ws.send_text(hello("x" * 48))
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_json()
        assert exc.value.code == CLOSE_UNAUTHORIZED


def test_first_message_must_be_hello(client: TestClient) -> None:
    with client.websocket_connect("/ws", headers={"origin": ORIGIN}) as ws:
        ws.send_text(json.dumps({"type": "user_text", "id": "m", "ts": 0, "data": {"text": "x"}}))
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_json()
        assert exc.value.code == CLOSE_UNAUTHORIZED


@pytest.mark.parametrize("headers", [{}, {"origin": "http://evil.example"}])
def test_bad_origin_is_rejected(client: TestClient, headers: dict[str, str]) -> None:
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws", headers=headers):
            pass


def test_only_one_connection_at_a_time(client: TestClient) -> None:
    with client.websocket_connect("/ws", headers={"origin": ORIGIN}) as first:
        first.send_text(hello())
        first.receive_json()
        with client.websocket_connect("/ws", headers={"origin": ORIGIN}) as second:
            with pytest.raises(WebSocketDisconnect) as exc:
                second.receive_json()
            assert exc.value.code == CLOSE_BUSY
    # after the first client leaves, a new one is accepted
    with client.websocket_connect("/ws", headers={"origin": ORIGIN}) as again:
        again.send_text(hello())
        assert again.receive_json()["type"] == "reply_chunk"


def test_settings_require_token_and_origin() -> None:
    with pytest.raises(ConfigError):
        Settings.from_env({"VED_ALLOWED_ORIGINS": ORIGIN})
    with pytest.raises(ConfigError):
        Settings.from_env({"VED_TOKEN": TOKEN})
    s = Settings.from_env({"VED_TOKEN": TOKEN, "VED_ALLOWED_ORIGINS": f"{ORIGIN}, file://"})
    assert s.allowed_origins == {ORIGIN, "file://"}
