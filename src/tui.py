"""Textual TUI client: a live, mouse-drawable shared ASCII canvas.

Click or drag on the canvas to paint with the current brush character and colour.
Number keys 1-9/0 pick a colour; any printable key sets the brush character;
`c` clears the board for everyone. Updates from other users appear in real time.
"""

from __future__ import annotations

import asyncio

from rich.text import Text
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static
from textual.reactive import reactive
from textual import events

from src.client import BoardClient
from src.canvas import PALETTE

# Map our palette names to Rich colour names.
_COLOR_MAP = {
    "white": "white", "red": "red3", "green": "green3", "yellow": "yellow3",
    "blue": "blue", "magenta": "magenta3", "cyan": "cyan3",
    "orange": "dark_orange", "pink": "hot_pink", "lime": "green_yellow",
}


class CanvasView(Static):
    """Renders the shared canvas and forwards mouse paints to the client."""

    DEFAULT_CSS = "CanvasView { background: $surface; }"

    def __init__(self, app_ref: "BoardApp"):
        super().__init__()
        self._app = app_ref

    def render(self) -> Text:
        canvas = self._app.client.canvas
        text = Text()
        for row in canvas.grid:
            for cell in row:
                style = _COLOR_MAP.get(cell.color, "white")
                text.append(cell.char, style=style)
            text.append("\n")
        return text

    def _paint_at(self, x: int, y: int) -> None:
        canvas = self._app.client.canvas
        if canvas.in_bounds(x, y):
            self._app.run_worker(
                self._app.client.paint(x, y, self._app.brush, self._app.color),
                exclusive=False,
            )
            canvas.set_cell(x, y, self._app.brush, self._app.color)
            self.refresh()

    def on_mouse_down(self, event: events.MouseDown) -> None:
        self._paint_at(event.x, event.y)

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if event.button:  # dragging
            self._paint_at(event.x, event.y)


class BoardApp(App):
    """The collaborative drawing application."""

    TITLE = "Collaborative ASCII Board"
    BINDINGS = [("c", "clear", "Clear"), ("q", "quit", "Quit")]

    brush: reactive[str] = reactive("#")
    color: reactive[str] = reactive("white")

    def __init__(self, uri: str, name: str):
        super().__init__()
        self.uri = uri
        self.client = BoardClient(name, on_update=self._safe_refresh)
        self._view: CanvasView | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        self._view = CanvasView(self)
        yield self._view
        yield Footer()

    async def on_mount(self) -> None:
        await self.client.connect(self.uri)
        self.run_worker(self.client.listen(), exclusive=False)
        self._update_subtitle()

    def _safe_refresh(self) -> None:
        if self._view is not None:
            self._view.refresh()
            self._update_subtitle()

    def _update_subtitle(self) -> None:
        users = ", ".join(self.client.users) or "(just you)"
        self.sub_title = f"brush '{self.brush}' [{self.color}] · online: {users}"

    def on_key(self, event: events.Key) -> None:
        if event.character and event.character in "1234567890":
            idx = (int(event.character) - 1) % len(PALETTE)
            self.color = PALETTE[idx]
            self._update_subtitle()
        elif event.character and event.character.isprintable() and len(event.character) == 1 \
                and event.character not in ("c", "q"):
            self.brush = event.character
            self._update_subtitle()

    async def action_clear(self) -> None:
        await self.client.clear()
        self.client.canvas.clear()
        self._safe_refresh()

    async def on_unmount(self) -> None:
        await self.client.close()
