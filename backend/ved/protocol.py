"""WebSocket message schemas (spec section 9).

Every message is an envelope ``{type, id, ts, data}``. Keep this file in sync with
``app/src/renderer/ws/protocol.ts``; both sides must change together.
"""

from __future__ import annotations

import time
import uuid
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _new_id() -> str:
    return f"msg_{uuid.uuid4().hex[:12]}"


def _now() -> int:
    return int(time.time())


# ---------------------------------------------------------------- frontend -> backend


class HelloData(_Model):
    token: str
    app_version: str


class Hello(_Model):
    type: Literal["hello"]
    id: str
    ts: int
    data: HelloData


class UserTextData(_Model):
    text: Annotated[str, Field(min_length=1, max_length=4000)]


class UserText(_Model):
    type: Literal["user_text"]
    id: str
    ts: int
    data: UserTextData


IncomingMessage = Annotated[Hello | UserText, Field(discriminator="type")]
incoming_adapter: TypeAdapter[Hello | UserText] = TypeAdapter(IncomingMessage)


# ---------------------------------------------------------------- backend -> frontend


class Outgoing(_Model):
    type: str
    id: str = Field(default_factory=_new_id)
    ts: int = Field(default_factory=_now)
    data: dict[str, Any] = Field(default_factory=dict)


def reply_chunk(text: str, *, reply_to: str | None = None, final: bool = True) -> Outgoing:
    data: dict[str, Any] = {"text": text, "final": final}
    if reply_to:
        data["reply_to"] = reply_to
    return Outgoing(type="reply_chunk", data=data)


def error(message: str) -> Outgoing:
    """A user-safe error. Never put stack traces, keys or chat content here."""
    return Outgoing(type="error", data={"message": message})
