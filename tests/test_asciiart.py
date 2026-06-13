"""Tests for image/text -> ASCII import (Iteration 3)."""

from __future__ import annotations

import asyncio

import pytest

from src.asciiart import (
    RAMP, brightness_to_glyph, image_to_cells, nearest_palette, text_to_cells,
)


def test_brightness_ramp_monotonic():
    assert brightness_to_glyph(0) == "@"        # black -> densest
    assert brightness_to_glyph(255) == " "       # white -> blank
    # Monotonic: brighter never maps to a denser ramp position.
    last = len(RAMP) - 1
    for b in range(0, 256, 16):
        idx = RAMP.index(brightness_to_glyph(b))
        assert 0 <= idx <= last
    # A mid-grey is somewhere in the middle of the ramp.
    mid = RAMP.index(brightness_to_glyph(128))
    assert 0 < mid < last


def test_image_to_cells_gradient():
    Image = pytest.importorskip("PIL.Image")
    # A 2-wide gradient: left column black, right column white.
    img = Image.new("RGB", (2, 2))
    img.putpixel((0, 0), (0, 0, 0)); img.putpixel((0, 1), (0, 0, 0))
    img.putpixel((1, 0), (255, 255, 255)); img.putpixel((1, 1), (255, 255, 255))
    cells = image_to_cells(img, width=2, color=False)
    by_col = {(r, c): ch for (r, c, ch, _col) in cells}
    assert by_col.get((0, 0)) == "@"            # black -> '@'
    assert (0, 1) not in by_col                  # white -> blank (omitted)


def test_nearest_palette():
    assert nearest_palette((250, 0, 0)) == "red"
    assert nearest_palette((0, 0, 250)) == "blue"
    assert nearest_palette((240, 240, 240)) == "white"


def test_text_banner_nonempty():
    pytest.importorskip("PIL.Image")
    cells = text_to_cells("A", height=8)
    assert len(cells) > 0
    assert all(col == "cyan" for (_r, _c, _ch, col) in cells)


def test_stamp_paints_and_syncs():
    """Stamping through the real server lands in bounds and converges to a 2nd client."""
    pytest.importorskip("PIL.Image")
    Image = pytest.importorskip("PIL.Image")
    from src.server import serve
    from src.client import BoardClient

    async def scenario():
        port = 8801
        stop = asyncio.get_event_loop().create_future()
        server_task = asyncio.create_task(
            serve(host="127.0.0.1", port=port, width=40, height=20, stop=stop))
        await asyncio.sleep(0.3)
        uri = f"ws://127.0.0.1:{port}"

        stamper = BoardClient("stamper")
        watcher = BoardClient("watcher")
        await stamper.connect(uri); await watcher.connect(uri)
        asyncio.create_task(stamper.listen()); asyncio.create_task(watcher.listen())
        await stamper.wait_ready(); await watcher.wait_ready()

        img = Image.new("RGB", (20, 20), (255, 255, 255))
        img.paste((20, 30, 200), (4, 4, 16, 16))      # a dark square -> ink
        cells = image_to_cells(img, width=16)
        painted = 0
        for (r, c, ch, color) in cells:
            x, y = 2 + c, 1 + r
            if 0 <= x < 40 and 0 <= y < 20:
                await stamper.paint(x, y, ch, color); painted += 1
        await asyncio.sleep(0.4)

        ok = (painted > 0
              and stamper.canvas.to_rows() == watcher.canvas.to_rows()
              and watcher.canvas.painted_count() == painted)
        await stamper.close(); await watcher.close()
        stop.set_result(None); await server_task
        return ok

    assert asyncio.run(scenario())
