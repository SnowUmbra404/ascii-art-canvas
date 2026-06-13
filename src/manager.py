"""Connection manager: tracks clients, assigns identities, broadcasts updates.

Decoupled from FastAPI so it can be unit-tested with fake/awaitable sockets. A
"client" is anything with an async `send_json(dict)` method.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from src.canvas import Canvas, PALETTE


# Distinct cursor colours assigned round-robin to joining users.
_USER_COLORS = [
    "#ff7b72", "#7ee787", "#79c0ff", "#d2a8ff", "#ffa657",
    "#f778ba", "#39d3c8", "#ffdf5d",
]
_ADJECTIVES = ["swift", "calm", "bold", "wise", "keen", "bright", "brave", "lucky"]
_ANIMALS = ["otter", "lynx", "raven", "koala", "fox", "heron", "ibex", "moth"]


@dataclass
class Member:
    id: int
    name: str
    color: str


class CanvasManager:
    def __init__(self, width: int = 60, height: int = 30):
        self.canvas = Canvas(width, height)
        self.members: dict = {}          # client -> Member
        self._counter = 0

    def _make_identity(self) -> Member:
        self._counter += 1
        i = self._counter
        name = f"{_ADJECTIVES[i % len(_ADJECTIVES)]}-{_ANIMALS[(i // len(_ADJECTIVES)) % len(_ANIMALS)]}"
        color = _USER_COLORS[i % len(_USER_COLORS)]
        return Member(id=i, name=name, color=color)

    def roster(self) -> list[dict]:
        return [
            {"id": m.id, "name": m.name, "color": m.color}
            for m in sorted(self.members.values(), key=lambda m: m.id)
        ]

    async def _broadcast(self, msg: dict, exclude=None) -> None:
        if not self.members:
            return
        await asyncio.gather(
            *[c.send_json(msg) for c in list(self.members) if c is not exclude],
            return_exceptions=True,
        )

    async def connect(self, client) -> Member:
        member = self._make_identity()
        self.members[client] = member
        # Initial state + identity + palette to the new client only.
        await client.send_json({
            "type": "init",
            "you": {"id": member.id, "name": member.name, "color": member.color},
            "canvas": self.canvas.snapshot(),
            "palette": PALETTE,
            "members": self.roster(),
        })
        await self._broadcast({"type": "members", "members": self.roster()},
                              exclude=client)
        return member

    async def disconnect(self, client) -> None:
        self.members.pop(client, None)
        await self._broadcast({"type": "members", "members": self.roster()})

    async def handle(self, client, msg: dict) -> None:
        mtype = msg.get("type")
        member = self.members.get(client)

        if mtype == "paint":
            x, y = int(msg.get("x", -1)), int(msg.get("y", -1))
            char = str(msg.get("char", " "))[:1]
            color = str(msg.get("color", "#e6edf3"))
            if self.canvas.paint(x, y, char, color):
                await self._broadcast(
                    {"type": "paint", "x": x, "y": y, "char": char, "color": color})

        elif mtype == "clear":
            self.canvas.clear()
            await self._broadcast({"type": "clear"})

        elif mtype == "cursor" and member is not None:
            x, y = int(msg.get("x", -1)), int(msg.get("y", -1))
            await self._broadcast(
                {"type": "cursor", "id": member.id, "name": member.name,
                 "color": member.color, "x": x, "y": y},
                exclude=client)
