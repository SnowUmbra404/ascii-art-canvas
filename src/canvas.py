"""Shared canvas model: a 2D grid of coloured characters.

Pure data structure with no I/O — this is the single source of truth that the
server holds authoritatively and every client mirrors. Kept deliberately simple
and fully testable.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# 16 terminal-friendly palette names (mapped to colours in the TUI client).
PALETTE = [
    "white", "red", "green", "yellow", "blue",
    "magenta", "cyan", "orange", "pink", "lime",
]

BLANK_CHAR = " "
BLANK_COLOR = "white"


@dataclass
class Cell:
    char: str = BLANK_CHAR
    color: str = BLANK_COLOR

    def is_blank(self) -> bool:
        return self.char == BLANK_CHAR


@dataclass
class Canvas:
    width: int = 80
    height: int = 24
    grid: list[list[Cell]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.grid:
            self.grid = [
                [Cell() for _ in range(self.width)]
                for _ in range(self.height)
            ]

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def set_cell(self, x: int, y: int, char: str, color: str = BLANK_COLOR) -> bool:
        """Paint a single cell. Returns True if the cell was actually changed."""
        if not self.in_bounds(x, y):
            return False
        char = (char or BLANK_CHAR)[:1]
        cell = self.grid[y][x]
        if cell.char == char and cell.color == color:
            return False
        cell.char = char
        cell.color = color
        return True

    def get_cell(self, x: int, y: int) -> Cell:
        return self.grid[y][x]

    def clear(self) -> None:
        for row in self.grid:
            for cell in row:
                cell.char = BLANK_CHAR
                cell.color = BLANK_COLOR

    def painted_count(self) -> int:
        return sum(1 for row in self.grid for cell in row if not cell.is_blank())

    def to_rows(self) -> list[str]:
        """Render as plain text rows (colours dropped) — handy for snapshots."""
        return ["".join(cell.char for cell in row) for row in self.grid]

    def to_dict(self) -> dict:
        """Serialize the full canvas (used for initial state sync)."""
        return {
            "width": self.width,
            "height": self.height,
            "cells": [
                [x, y, cell.char, cell.color]
                for y, row in enumerate(self.grid)
                for x, cell in enumerate(row)
                if not cell.is_blank()
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Canvas":
        canvas = cls(width=data["width"], height=data["height"])
        for x, y, char, color in data.get("cells", []):
            canvas.set_cell(x, y, char, color)
        return canvas
