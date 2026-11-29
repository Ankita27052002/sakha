"""FastAPI app exposing the single WebSocket used by the Electron frontend (spec section 9)."""

from __future__ import annotations

import asyncio
import hmac
import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from . import __version__, protocol
from .config import Settings

log = logging.getLogger("ved.server")

# Application-defined close codes (4000-4999).
CLOSE_UNAUTHORIZED = 4401
CLOSE_BUSY = 4409
CLOSE_PROTOCOL = 4400
CLOSE_POLICY = 1008


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(title="Ved backend", version=__version__, docs_url=None, redoc_url=None)
    lock = asyncio.Lock()  # one active connection at a time
    state = {"active": False}

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket) -> None:
        origin = ws.headers.get("origin", "")
        if origin not in settings.allowed_origins:
            log.warning("rejected websocket: origin not allowed")
            await ws.close(code=CLOSE_POLICY)
            return

        async with lock:
            busy = state["active"]
            state["active"] = True
        if busy:
            await ws.accept()
            await ws.close(code=CLOSE_BUSY, reason="another client is connected")
            return  # leave state["active"] alone: the first client still owns it

        try:
            await ws.accept()
            if not await _authenticate(ws, settings):
                return
            log.info("frontend connected")
            await _send(ws, protocol.reply_chunk("Hey. …I'm here."))
            await _serve(ws)
        except WebSocketDisconnect:
            log.info("frontend disconnected")
        finally:
            state["active"] = False

    return app


async def _authenticate(ws: WebSocket, settings: Settings) -> bool:
    """The first message must be ``hello`` carrying the startup token."""
    try:
        raw = await asyncio.wait_for(ws.receive_text(), timeout=settings.hello_timeout_s)
        msg = protocol.incoming_adapter.validate_json(raw)
    except (TimeoutError, ValidationError):
        await ws.close(code=CLOSE_UNAUTHORIZED)
        return False

    if not isinstance(msg, protocol.Hello) or not hmac.compare_digest(
        msg.data.token.encode(), settings.token.encode()
    ):
        log.warning("rejected websocket: bad or missing token")
        await ws.close(code=CLOSE_UNAUTHORIZED)
        return False
    return True


async def _serve(ws: WebSocket) -> None:
    while True:
        raw = await ws.receive_text()
        try:
            msg = protocol.incoming_adapter.validate_json(raw)
        except ValidationError:
            await _send(ws, protocol.error("I didn't understand that message."))
            continue

        if isinstance(msg, protocol.UserText):
            # Step 1 placeholder: the persona agent + LLM replace this in step 2.
            await _send(
                ws,
                protocol.reply_chunk(
                    f"I heard you: “{msg.data.text}”. …I can't think yet, give me a day.",
                    reply_to=msg.id,
                ),
            )
        elif isinstance(msg, protocol.Hello):
            await _send(ws, protocol.error("Already connected."))


async def _send(ws: WebSocket, msg: protocol.Outgoing) -> None:
    await ws.send_text(msg.model_dump_json())
