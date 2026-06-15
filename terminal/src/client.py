"""Async board client: connects to the server and mirrors the shared canvas.

This is transport/UI-agnostic — the Textual TUI and the headless demo both drive
it. It keeps a local Canvas in sync with server broadcasts and exposes simple
paint/clear/cursor calls.
"""

from __future__ import annotations

import asyncio
from typing import Callable, Optional

import websockets

from src.canvas import Canvas
from src import protocol


class BoardClient:
    def __init__(self, name: str, on_update: Optional[Callable[[], None]] = None):
        self.name = name
        self.canvas: Canvas = Canvas()
        self.users: list[str] = []
        self.cursors: dict[str, tuple[int, int]] = {}
        self.you: str = name
        self._ws = None
        self._on_update = on_update
        self._ready = asyncio.Event()

    async def connect(self, uri: str) -> None:
        self._ws = await websockets.connect(uri)
        await self._ws.send(protocol.encode(protocol.join(self.name)))

    async def _apply(self, msg: dict) -> None:
        t = msg.get("type")
        if t == "state":
            self.canvas = Canvas.from_dict(msg["canvas"])
            self.you = msg.get("you", self.name)
            self.users = msg.get("users", [])
            self._ready.set()
        elif t == "paint":
            self.canvas.set_cell(msg["x"], msg["y"], msg["char"], msg["color"])
        elif t == "clear":
            self.canvas.clear()
        elif t == "presence":
            self.users = msg.get("users", [])
        elif t == "cursor":
            self.cursors[msg["name"]] = (msg["x"], msg["y"])
        if self._on_update:
            self._on_update()

    async def listen(self) -> None:
        """Consume server messages until the connection closes."""
        try:
            async for raw in self._ws:
                await self._apply(protocol.decode(raw))
        except websockets.ConnectionClosed:
            pass

    async def wait_ready(self, timeout: float = 5.0) -> None:
        await asyncio.wait_for(self._ready.wait(), timeout)

    # --- outbound actions ---------------------------------------------------

    async def paint(self, x: int, y: int, char: str, color: str = "white") -> None:
        await self._ws.send(protocol.encode(protocol.paint(x, y, char, color)))

    async def clear(self) -> None:
        await self._ws.send(protocol.encode(protocol.clear()))

    async def move_cursor(self, x: int, y: int) -> None:
        await self._ws.send(protocol.encode(protocol.cursor(x, y)))

    async def close(self) -> None:
        if self._ws is not None:
            await self._ws.close()
