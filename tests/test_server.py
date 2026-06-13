"""Integration tests for the server <-> client sync, plus the demo."""

import asyncio
import pytest

from src.server import serve
from src.client import BoardClient
from src.demo import run_demo

# Use a distinct port per test to avoid collisions.
_PORT = iter(range(8810, 8900))


async def _spin_server(port, width=20, height=8):
    stop = asyncio.get_event_loop().create_future()
    task = asyncio.create_task(serve("127.0.0.1", port, width, height, stop=stop))
    await asyncio.sleep(0.25)
    return stop, task


class TestServerSync:
    @pytest.mark.asyncio
    async def test_initial_state_on_join(self):
        port = next(_PORT)
        stop, task = await _spin_server(port)
        try:
            c = BoardClient("solo")
            await c.connect(f"ws://127.0.0.1:{port}")
            asyncio.create_task(c.listen())
            await c.wait_ready()
            assert c.canvas.width == 20 and c.canvas.height == 8
            assert c.you == "solo"
            assert "solo" in c.users
            await c.close()
        finally:
            stop.set_result(None)
            await task

    @pytest.mark.asyncio
    async def test_paint_broadcasts_to_other_client(self):
        port = next(_PORT)
        stop, task = await _spin_server(port)
        try:
            a = BoardClient("a")
            b = BoardClient("b")
            await a.connect(f"ws://127.0.0.1:{port}")
            await b.connect(f"ws://127.0.0.1:{port}")
            asyncio.create_task(a.listen())
            asyncio.create_task(b.listen())
            await a.wait_ready()
            await b.wait_ready()

            await a.paint(5, 2, "Z", "green")
            await asyncio.sleep(0.2)
            # b should have received a's paint.
            assert b.canvas.get_cell(5, 2).char == "Z"
            assert b.canvas.get_cell(5, 2).color == "green"
            await a.close()
            await b.close()
        finally:
            stop.set_result(None)
            await task

    @pytest.mark.asyncio
    async def test_late_joiner_gets_existing_state(self):
        port = next(_PORT)
        stop, task = await _spin_server(port)
        try:
            a = BoardClient("a")
            await a.connect(f"ws://127.0.0.1:{port}")
            asyncio.create_task(a.listen())
            await a.wait_ready()
            await a.paint(1, 1, "Q", "red")
            await asyncio.sleep(0.15)

            # b joins AFTER the paint — must still see it via initial state.
            b = BoardClient("b")
            await b.connect(f"ws://127.0.0.1:{port}")
            asyncio.create_task(b.listen())
            await b.wait_ready()
            assert b.canvas.get_cell(1, 1).char == "Q"
            await a.close()
            await b.close()
        finally:
            stop.set_result(None)
            await task

    @pytest.mark.asyncio
    async def test_clear_broadcasts(self):
        port = next(_PORT)
        stop, task = await _spin_server(port)
        try:
            a = BoardClient("a")
            b = BoardClient("b")
            await a.connect(f"ws://127.0.0.1:{port}")
            await b.connect(f"ws://127.0.0.1:{port}")
            asyncio.create_task(a.listen())
            asyncio.create_task(b.listen())
            await a.wait_ready()
            await b.wait_ready()
            await a.paint(2, 2, "X")
            await asyncio.sleep(0.15)
            await b.clear()
            await asyncio.sleep(0.15)
            assert a.canvas.painted_count() == 0
            await a.close()
            await b.close()
        finally:
            stop.set_result(None)
            await task

    @pytest.mark.asyncio
    async def test_disconnect_preserves_state_and_presence(self):
        port = next(_PORT)
        stop, task = await _spin_server(port)
        try:
            a = BoardClient("a")
            b = BoardClient("b")
            await a.connect(f"ws://127.0.0.1:{port}")
            await b.connect(f"ws://127.0.0.1:{port}")
            asyncio.create_task(a.listen())
            asyncio.create_task(b.listen())
            await a.wait_ready()
            await b.wait_ready()
            await a.paint(3, 3, "K", "cyan")
            await asyncio.sleep(0.15)
            await a.close()       # a disconnects
            await asyncio.sleep(0.2)
            # State survives; presence updates to just b.
            assert b.canvas.get_cell(3, 3).char == "K"
            assert b.users == ["b"]
            await b.close()
        finally:
            stop.set_result(None)
            await task


class TestDemo:
    @pytest.mark.asyncio
    async def test_demo_converges(self):
        result = await run_demo(port=next(_PORT))
        assert result["converged"] is True
        assert result["alice_painted"] == result["bob_painted"] > 0
        assert result["users"] == ["alice", "bob"]
