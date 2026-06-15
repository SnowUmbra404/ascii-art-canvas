"""Authoritative WebSocket server for the shared ASCII canvas.

Holds the single source-of-truth Canvas. On join, a client receives the full
state; thereafter every paint/clear is applied to the shared canvas and
broadcast to all connected clients. Disconnections are handled gracefully and
never lose canvas state.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

import websockets

from src.canvas import Canvas
from src import protocol
from src.protocol import ProtocolError

logger = logging.getLogger(__name__)


@dataclass
class BoardServer:
    width: int = 80
    height: int = 24
    canvas: Canvas = field(init=False)
    clients: dict = field(default_factory=dict)  # ws -> name
    _counter: int = 0

    def __post_init__(self) -> None:
        self.canvas = Canvas(self.width, self.height)

    # --- helpers ------------------------------------------------------------

    def user_list(self) -> list[str]:
        return sorted(self.clients.values())

    async def _broadcast(self, msg: dict, exclude=None) -> None:
        if not self.clients:
            return
        raw = protocol.encode(msg)
        await asyncio.gather(
            *[ws.send(raw) for ws in list(self.clients) if ws is not exclude],
            return_exceptions=True,
        )

    # --- message handling ---------------------------------------------------

    async def _on_message(self, ws, msg: dict) -> None:
        mtype = msg.get("type")

        if mtype == "paint":
            x, y, char, color = protocol.require(msg, "x", "y", "char", "color")
            if self.canvas.set_cell(int(x), int(y), char, color):
                await self._broadcast(protocol.paint(int(x), int(y), char, color))

        elif mtype == "clear":
            self.canvas.clear()
            await self._broadcast(protocol.clear())

        elif mtype == "cursor":
            x, y = protocol.require(msg, "x", "y")
            name = self.clients.get(ws, "?")
            await self._broadcast(
                protocol.cursor_broadcast(name, int(x), int(y)), exclude=ws)

        else:
            raise ProtocolError(f"unknown message type {mtype!r}")

    async def handler(self, ws) -> None:
        """Lifecycle for a single connected client."""
        # First message must be a join.
        try:
            raw = await ws.recv()
            join_msg = protocol.decode(raw)
            if join_msg.get("type") != "join":
                await ws.close(code=1002, reason="expected join")
                return
            self._counter += 1
            name = join_msg.get("name") or f"user{self._counter}"
        except (websockets.ConnectionClosed, ProtocolError):
            return

        self.clients[ws] = name
        logger.info("join: %s (%d online)", name, len(self.clients))

        # Send full state, then announce presence to everyone.
        await ws.send(protocol.encode(
            protocol.state(self.canvas.to_dict(), name, self.user_list())))
        await self._broadcast(protocol.presence(self.user_list()))

        try:
            async for raw in ws:
                try:
                    await self._on_message(ws, protocol.decode(raw))
                except ProtocolError as e:
                    logger.warning("bad message from %s: %s", name, e)
        except websockets.ConnectionClosed:
            pass
        finally:
            self.clients.pop(ws, None)
            logger.info("leave: %s (%d online)", name, len(self.clients))
            await self._broadcast(protocol.presence(self.user_list()))


async def serve(host: str = "0.0.0.0", port: int = 8765,
                width: int = 80, height: int = 24,
                stop: asyncio.Future | None = None) -> None:
    server = BoardServer(width=width, height=height)
    async with websockets.serve(server.handler, host, port):
        logger.info("ASCII board server on ws://%s:%d (%dx%d)", host, port, width, height)
        if stop is not None:
            await stop
        else:
            await asyncio.Future()  # run forever
