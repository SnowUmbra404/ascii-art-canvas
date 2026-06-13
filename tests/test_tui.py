"""Headless tests for the Textual TUI client, driven against a real server."""

import asyncio
import pytest

from src.server import serve
from src.tui import BoardApp, _COLOR_MAP
from src.canvas import PALETTE

_PORT = iter(range(8900, 8980))


async def _spin_server(port, width=20, height=8):
    stop = asyncio.get_event_loop().create_future()
    task = asyncio.create_task(serve("127.0.0.1", port, width, height, stop=stop))
    await asyncio.sleep(0.25)
    return stop, task


class TestColorMap:
    def test_every_palette_color_mapped(self):
        for name in PALETTE:
            assert name in _COLOR_MAP


class TestBoardApp:
    @pytest.mark.asyncio
    async def test_app_connects_and_receives_state(self):
        port = next(_PORT)
        stop, task = await _spin_server(port)
        try:
            app = BoardApp(f"ws://127.0.0.1:{port}", "tester")
            async with app.run_test() as pilot:
                await pilot.pause()
                await app.client.wait_ready(timeout=5)
                assert app.client.canvas.width == 20
                assert "tester" in app.client.users
        finally:
            stop.set_result(None)
            await task

    @pytest.mark.asyncio
    async def test_number_key_changes_color(self):
        port = next(_PORT)
        stop, task = await _spin_server(port)
        try:
            app = BoardApp(f"ws://127.0.0.1:{port}", "tester")
            async with app.run_test() as pilot:
                await pilot.pause()
                await app.client.wait_ready(timeout=5)
                await pilot.press("2")
                await pilot.pause()
                assert app.color == PALETTE[1]
        finally:
            stop.set_result(None)
            await task

    @pytest.mark.asyncio
    async def test_printable_key_sets_brush(self):
        port = next(_PORT)
        stop, task = await _spin_server(port)
        try:
            app = BoardApp(f"ws://127.0.0.1:{port}", "tester")
            async with app.run_test() as pilot:
                await pilot.pause()
                await app.client.wait_ready(timeout=5)
                await pilot.press("z")
                await pilot.pause()
                assert app.brush == "z"
        finally:
            stop.set_result(None)
            await task
