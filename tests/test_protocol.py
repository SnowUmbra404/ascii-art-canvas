"""Tests for the wire protocol."""

import pytest
from src import protocol
from src.protocol import ProtocolError, require


class TestEncodeDecode:
    def test_roundtrip(self):
        msg = protocol.paint(3, 4, "X", "red")
        assert protocol.decode(protocol.encode(msg)) == msg

    def test_decode_rejects_bad_json(self):
        with pytest.raises(ProtocolError):
            protocol.decode("{not json")

    def test_decode_rejects_non_object(self):
        with pytest.raises(ProtocolError):
            protocol.decode("[1, 2, 3]")

    def test_decode_requires_type(self):
        with pytest.raises(ProtocolError):
            protocol.decode('{"x": 1}')


class TestConstructors:
    def test_join(self):
        assert protocol.join("alice") == {"type": "join", "name": "alice"}

    def test_paint_coerces_and_truncates(self):
        msg = protocol.paint("5", "6", "AB", "blue")
        assert msg == {"type": "paint", "x": 5, "y": 6, "char": "A", "color": "blue"}

    def test_clear(self):
        assert protocol.clear() == {"type": "clear"}

    def test_cursor(self):
        assert protocol.cursor(1, 2) == {"type": "cursor", "x": 1, "y": 2}

    def test_state(self):
        msg = protocol.state({"width": 1, "height": 1, "cells": []}, "me", ["me", "you"])
        assert msg["type"] == "state"
        assert msg["you"] == "me"
        assert msg["users"] == ["me", "you"]

    def test_presence(self):
        assert protocol.presence(["a", "b"]) == {"type": "presence", "users": ["a", "b"]}

    def test_cursor_broadcast(self):
        assert protocol.cursor_broadcast("bob", 3, 4) == {
            "type": "cursor", "name": "bob", "x": 3, "y": 4}


class TestRequire:
    def test_returns_fields(self):
        msg = protocol.paint(1, 2, "X", "red")
        assert require(msg, "x", "y", "char") == (1, 2, "X")

    def test_raises_on_missing(self):
        with pytest.raises(ProtocolError):
            require({"type": "paint"}, "x")
