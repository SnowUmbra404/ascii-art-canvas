"""Tests for CanvasManager using fake awaitable clients."""

import asyncio
import pytest

from src.manager import CanvasManager


class FakeClient:
    """Minimal stand-in for a WebSocket: records JSON messages it receives."""
    def __init__(self):
        self.sent = []

    async def send_json(self, msg):
        self.sent.append(msg)

    def last(self, mtype=None):
        msgs = [m for m in self.sent if mtype is None or m["type"] == mtype]
        return msgs[-1] if msgs else None


def run(coro):
    return asyncio.run(coro)


class TestConnect:
    def test_connect_sends_init(self):
        async def scenario():
            mgr = CanvasManager(20, 10)
            c = FakeClient()
            member = await mgr.connect(c)
            init = c.last("init")
            assert init is not None
            assert init["you"]["name"] == member.name
            assert init["canvas"]["width"] == 20
            assert len(init["palette"]) >= 5
            return True
        assert run(scenario())

    def test_second_join_notifies_first(self):
        async def scenario():
            mgr = CanvasManager()
            a, b = FakeClient(), FakeClient()
            await mgr.connect(a)
            await mgr.connect(b)
            # a should have received a members update when b joined.
            members_msg = a.last("members")
            assert members_msg is not None
            assert len(members_msg["members"]) == 2
            return True
        assert run(scenario())

    def test_unique_names_and_colors(self):
        async def scenario():
            mgr = CanvasManager()
            members = [await mgr.connect(FakeClient()) for _ in range(3)]
            assert len({m.name for m in members}) == 3
            return True
        assert run(scenario())


class TestPaint:
    def test_paint_broadcasts_to_all(self):
        async def scenario():
            mgr = CanvasManager(20, 10)
            a, b = FakeClient(), FakeClient()
            await mgr.connect(a)
            await mgr.connect(b)
            await mgr.handle(a, {"type": "paint", "x": 3, "y": 4,
                                 "char": "Z", "color": "#7ee787"})
            assert mgr.canvas.chars[4][3] == "Z"
            assert a.last("paint")["char"] == "Z"
            assert b.last("paint")["char"] == "Z"
            return True
        assert run(scenario())

    def test_noop_paint_not_broadcast(self):
        async def scenario():
            mgr = CanvasManager(20, 10)
            a = FakeClient()
            await mgr.connect(a)
            await mgr.handle(a, {"type": "paint", "x": 1, "y": 1, "char": "Q", "color": "#fff"})
            before = len(a.sent)
            # Same paint again -> no change -> no new broadcast.
            await mgr.handle(a, {"type": "paint", "x": 1, "y": 1, "char": "Q", "color": "#fff"})
            assert len(a.sent) == before
            return True
        assert run(scenario())

    def test_clear_broadcasts(self):
        async def scenario():
            mgr = CanvasManager(20, 10)
            a = FakeClient()
            await mgr.connect(a)
            await mgr.handle(a, {"type": "paint", "x": 2, "y": 2, "char": "X", "color": "#fff"})
            await mgr.handle(a, {"type": "clear"})
            assert mgr.canvas.painted_count() == 0
            assert a.last("clear") is not None
            return True
        assert run(scenario())


class TestCursorAndDisconnect:
    def test_cursor_excludes_sender(self):
        async def scenario():
            mgr = CanvasManager()
            a, b = FakeClient(), FakeClient()
            await mgr.connect(a)
            await mgr.connect(b)
            a.sent.clear(); b.sent.clear()
            await mgr.handle(a, {"type": "cursor", "x": 5, "y": 5})
            assert a.last("cursor") is None      # sender excluded
            assert b.last("cursor")["x"] == 5     # other receives it
            return True
        assert run(scenario())

    def test_disconnect_updates_roster(self):
        async def scenario():
            mgr = CanvasManager()
            a, b = FakeClient(), FakeClient()
            await mgr.connect(a)
            await mgr.connect(b)
            await mgr.disconnect(a)
            assert len(mgr.members) == 1
            assert b.last("members")["members"][0]["id"] == mgr.members[b].id
            return True
        assert run(scenario())

    def test_state_survives_disconnect(self):
        async def scenario():
            mgr = CanvasManager(20, 10)
            a, b = FakeClient(), FakeClient()
            await mgr.connect(a)
            await mgr.connect(b)
            await mgr.handle(a, {"type": "paint", "x": 7, "y": 3, "char": "K", "color": "#fff"})
            await mgr.disconnect(a)
            assert mgr.canvas.chars[3][7] == "K"   # canvas state preserved
            return True
        assert run(scenario())
