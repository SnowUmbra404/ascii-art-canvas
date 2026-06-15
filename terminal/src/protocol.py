"""Wire protocol: JSON messages exchanged between server and clients.

Message types
-------------
client -> server:
  join   {type, name}
  paint  {type, x, y, char, color}
  clear  {type}
  cursor {type, x, y}

server -> client:
  state    {type, canvas, you, users}   full snapshot on join
  paint    {type, x, y, char, color}     a cell changed
  clear    {type}                        canvas wiped
  presence {type, users}                 user list changed
  cursor   {type, name, x, y}            another user's cursor moved
"""

from __future__ import annotations

import json
from typing import Any


class ProtocolError(ValueError):
    """Raised when a message cannot be parsed or is missing required fields."""


def encode(msg: dict) -> str:
    return json.dumps(msg, separators=(",", ":"))


def decode(raw: str) -> dict:
    try:
        msg = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as e:
        raise ProtocolError(f"invalid JSON: {e}") from e
    if not isinstance(msg, dict) or "type" not in msg:
        raise ProtocolError("message must be an object with a 'type'")
    return msg


# --- client -> server constructors -----------------------------------------

def join(name: str) -> dict:
    return {"type": "join", "name": name}


def paint(x: int, y: int, char: str, color: str = "white") -> dict:
    return {"type": "paint", "x": int(x), "y": int(y), "char": char[:1], "color": color}


def clear() -> dict:
    return {"type": "clear"}


def cursor(x: int, y: int) -> dict:
    return {"type": "cursor", "x": int(x), "y": int(y)}


# --- server -> client constructors -----------------------------------------

def state(canvas_dict: dict, you: str, users: list[str]) -> dict:
    return {"type": "state", "canvas": canvas_dict, "you": you, "users": users}


def presence(users: list[str]) -> dict:
    return {"type": "presence", "users": users}


def cursor_broadcast(name: str, x: int, y: int) -> dict:
    return {"type": "cursor", "name": name, "x": int(x), "y": int(y)}


def require(msg: dict, *fields: str) -> tuple[Any, ...]:
    """Return the requested fields, raising ProtocolError if any are missing."""
    out = []
    for f in fields:
        if f not in msg:
            raise ProtocolError(f"missing field '{f}' in {msg.get('type')!r} message")
        out.append(msg[f])
    return tuple(out)
