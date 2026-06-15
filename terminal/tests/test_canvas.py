"""Tests for the shared Canvas model."""

import pytest
from src.canvas import Canvas, Cell, BLANK_CHAR


class TestCanvas:
    def test_default_dimensions(self):
        c = Canvas()
        assert c.width == 80 and c.height == 24
        assert len(c.grid) == 24 and len(c.grid[0]) == 80

    def test_starts_blank(self):
        c = Canvas(10, 5)
        assert c.painted_count() == 0
        assert all(cell.is_blank() for row in c.grid for cell in row)

    def test_set_and_get_cell(self):
        c = Canvas(10, 10)
        assert c.set_cell(3, 4, "X", "red") is True
        cell = c.get_cell(3, 4)
        assert cell.char == "X" and cell.color == "red"

    def test_set_cell_returns_false_when_unchanged(self):
        c = Canvas(10, 10)
        c.set_cell(1, 1, "A", "blue")
        assert c.set_cell(1, 1, "A", "blue") is False

    def test_out_of_bounds_rejected(self):
        c = Canvas(5, 5)
        assert c.set_cell(-1, 0, "X") is False
        assert c.set_cell(5, 0, "X") is False
        assert c.set_cell(0, 5, "X") is False
        assert c.painted_count() == 0

    def test_char_truncated_to_one(self):
        c = Canvas(5, 5)
        c.set_cell(0, 0, "ABC", "white")
        assert c.get_cell(0, 0).char == "A"

    def test_clear(self):
        c = Canvas(5, 5)
        c.set_cell(0, 0, "X")
        c.set_cell(4, 4, "Y")
        c.clear()
        assert c.painted_count() == 0

    def test_painted_count(self):
        c = Canvas(5, 5)
        c.set_cell(0, 0, "X")
        c.set_cell(1, 1, "Y")
        c.set_cell(2, 2, " ")  # blank stays blank
        assert c.painted_count() == 2

    def test_to_rows(self):
        c = Canvas(3, 2)
        c.set_cell(0, 0, "A")
        c.set_cell(2, 1, "B")
        rows = c.to_rows()
        assert rows == ["A  ", "  B"]

    def test_serialize_roundtrip(self):
        c = Canvas(10, 8)
        c.set_cell(2, 3, "@", "green")
        c.set_cell(7, 6, "*", "yellow")
        restored = Canvas.from_dict(c.to_dict())
        assert restored.to_rows() == c.to_rows()
        assert restored.get_cell(2, 3).color == "green"

    def test_serialize_only_includes_painted(self):
        c = Canvas(100, 100)
        c.set_cell(0, 0, "X")
        data = c.to_dict()
        assert len(data["cells"]) == 1
