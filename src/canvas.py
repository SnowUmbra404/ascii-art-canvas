"""In-memory shared grid for the collaborative canvas.

Authoritative server-side state: a 2D grid of coloured ASCII characters. Pure and
fully testable — no FastAPI / WebSocket concerns leak in here.
"""

from __future__ import annotations

from dataclasses import dataclass, field

BLANK = " "
DEFAULT_COLOR = "#e6edf3"

# A pleasant fixed palette offered to the browser UI.
PALETTE = [
    "#e6edf3", "#ff7b72", "#7ee787", "#ffa657", "#79c0ff",
    "#d2a8ff", "#39d3c8", "#f778ba", "#ffdf5d", "#a5d6ff",
]


@dataclass
class Canvas:
    width: int = 60
    height: int = 30
    chars: list[list[str]] = field(default_factory=list)
    colors: list[list[str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.chars:
            self.chars = [[BLANK] * self.width for _ in range(self.height)]
            self.colors = [[DEFAULT_COLOR] * self.width for _ in range(self.height)]

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def paint(self, x: int, y: int, char: str, color: str = DEFAULT_COLOR) -> bool:
        """Set one cell. Returns True if it actually changed."""
        if not self.in_bounds(x, y):
            return False
        char = (char or BLANK)[:1]
        if self.chars[y][x] == char and self.colors[y][x] == color:
            return False
        self.chars[y][x] = char
        self.colors[y][x] = color
        return True

    def clear(self) -> None:
        for y in range(self.height):
            for x in range(self.width):
                self.chars[y][x] = BLANK
                self.colors[y][x] = DEFAULT_COLOR

    def painted_count(self) -> int:
        return sum(1 for row in self.chars for c in row if c != BLANK)

    def to_rows(self) -> list[str]:
        return ["".join(row) for row in self.chars]

    def snapshot(self) -> dict:
        """Compact full-state payload: only non-blank cells."""
        cells = [
            [x, y, self.chars[y][x], self.colors[y][x]]
            for y in range(self.height)
            for x in range(self.width)
            if self.chars[y][x] != BLANK
        ]
        return {"width": self.width, "height": self.height, "cells": cells}

    @classmethod
    def from_snapshot(cls, data: dict) -> "Canvas":
        c = cls(width=data["width"], height=data["height"])
        for x, y, char, color in data.get("cells", []):
            c.paint(x, y, char, color)
        return c
