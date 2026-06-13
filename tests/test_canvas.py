"""Tests for the in-memory Canvas grid."""

import pytest
from src.canvas import Canvas, BLANK, DEFAULT_COLOR


class TestCanvas:
    def test_dimensions(self):
        c = Canvas(60, 30)
        assert c.width == 60 and c.height == 30
        assert len(c.chars) == 30 and len(c.chars[0]) == 60

    def test_starts_blank(self):
        c = Canvas(10, 5)
        assert c.painted_count() == 0

    def test_paint_changes_cell(self):
        c = Canvas(10, 10)
        assert c.paint(2, 3, "X", "#ff0000") is True
        assert c.chars[3][2] == "X"
        assert c.colors[3][2] == "#ff0000"

    def test_paint_unchanged_returns_false(self):
        c = Canvas(10, 10)
        c.paint(1, 1, "A", "#fff")
        assert c.paint(1, 1, "A", "#fff") is False

    def test_paint_out_of_bounds(self):
        c = Canvas(5, 5)
        assert c.paint(-1, 0, "X") is False
        assert c.paint(5, 0, "X") is False
        assert c.paint(0, 5, "X") is False
        assert c.painted_count() == 0

    def test_char_truncated(self):
        c = Canvas(5, 5)
        c.paint(0, 0, "ABC")
        assert c.chars[0][0] == "A"

    def test_clear(self):
        c = Canvas(5, 5)
        c.paint(0, 0, "X")
        c.paint(4, 4, "Y")
        c.clear()
        assert c.painted_count() == 0
        assert c.colors[0][0] == DEFAULT_COLOR

    def test_to_rows(self):
        c = Canvas(3, 2)
        c.paint(0, 0, "A")
        c.paint(2, 1, "B")
        assert c.to_rows() == ["A  ", "  B"]

    def test_snapshot_only_painted(self):
        c = Canvas(50, 50)
        c.paint(1, 1, "X", "#abc")
        snap = c.snapshot()
        assert snap["width"] == 50
        assert snap["cells"] == [[1, 1, "X", "#abc"]]

    def test_snapshot_roundtrip(self):
        c = Canvas(20, 10)
        c.paint(3, 4, "@", "#7ee787")
        c.paint(9, 8, "*", "#79c0ff")
        restored = Canvas.from_snapshot(c.snapshot())
        assert restored.to_rows() == c.to_rows()
        assert restored.colors[4][3] == "#7ee787"
