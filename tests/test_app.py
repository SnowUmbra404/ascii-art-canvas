"""End-to-end tests via FastAPI TestClient, including real WebSocket sync."""

import pytest
from fastapi.testclient import TestClient

from src.app import create_app


@pytest.fixture
def client():
    return TestClient(create_app(width=20, height=10))


class TestHttpRoutes:
    def test_index_served(self, client):
        r = client.get("/")
        assert r.status_code == 200
        assert "ASCII" in r.text

    def test_health(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["size"] == [20, 10]

    def test_static_served(self, client):
        r = client.get("/static/app.js")
        assert r.status_code == 200
        assert "WebSocket" in r.text


class TestWebSocket:
    def test_connect_receives_init(self, client):
        with client.websocket_connect("/ws") as ws:
            msg = ws.receive_json()
            assert msg["type"] == "init"
            assert msg["canvas"]["width"] == 20
            assert "you" in msg and msg["you"]["name"]
            assert len(msg["palette"]) >= 5

    def test_paint_broadcasts_between_two_clients(self, client):
        with client.websocket_connect("/ws") as a, \
             client.websocket_connect("/ws") as b:
            a.receive_json()  # init for a
            b.receive_json()  # init for b
            # a may also receive a 'members' update when b joined — drain non-paint.
            a.send_json({"type": "paint", "x": 4, "y": 2, "char": "Z", "color": "#7ee787"})

            got = _wait_for(b, "paint")
            assert got["x"] == 4 and got["y"] == 2 and got["char"] == "Z"

    def test_clear_broadcasts(self, client):
        with client.websocket_connect("/ws") as a, \
             client.websocket_connect("/ws") as b:
            a.receive_json(); b.receive_json()
            a.send_json({"type": "paint", "x": 1, "y": 1, "char": "X", "color": "#fff"})
            _wait_for(b, "paint")
            a.send_json({"type": "clear"})
            assert _wait_for(b, "clear")["type"] == "clear"

    def test_members_update_on_join(self, client):
        with client.websocket_connect("/ws") as a:
            a.receive_json()  # init
            with client.websocket_connect("/ws") as b:
                b.receive_json()  # init for b
                # a should be told the roster grew to 2.
                msg = _wait_for(a, "members")
                assert len(msg["members"]) == 2

    def test_health_reflects_paint(self, client):
        with client.websocket_connect("/ws") as a:
            a.receive_json()
            a.send_json({"type": "paint", "x": 0, "y": 0, "char": "@", "color": "#fff"})
            _wait_for(a, "paint")
            assert client.get("/health").json()["painted"] == 1


def _wait_for(ws, mtype, limit=10):
    """Receive messages until one of the wanted type arrives."""
    for _ in range(limit):
        msg = ws.receive_json()
        if msg["type"] == mtype:
            return msg
    raise AssertionError(f"did not receive a {mtype!r} message")
