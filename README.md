# Real-time Collaborative ASCII Art Canvas

A web-based, real-time collaborative ASCII art canvas. Open the page in several
browser tabs (or share it on a LAN), and everyone paints together on a shared
grid — every keystroke and stroke is broadcast live, with named coloured cursors
showing where each collaborator is.

```
 http://localhost:8000
 ┌──────────────────────────────────────────┐
 │ ⌨ Collaborative ASCII Canvas   ● live     │
 │ brush [#]  ●●●●●●●●●●  [Clear]  ● calm-otter ● bold-otter
 │ ┌────────────────────────────────────────┐│
 │ │   H I                                  ││  ← painted by calm-otter
 │ │   # #          bold-otter▕             ││  ← bold-otter's live cursor
 │ │                                        ││
 │ └────────────────────────────────────────┘│
 └──────────────────────────────────────────┘
```

## Features

- **FastAPI + WebSockets** backend with an authoritative in-memory grid.
- **Plain-JS frontend** (no framework) rendering the grid as coloured `<span>` cells.
- **Live presence** — each user gets a generated name (`calm-otter`) and colour;
  the roster updates as people join/leave.
- **Remote cursors** — see where others are pointing, labelled and colour-coded.
- **10-colour palette**, single-character brush, click-and-drag painting.
- **Late joiners get the full canvas** instantly via an `init` snapshot.
- **`/health` endpoint** reporting members, painted cells, and grid size.

## Architecture

```
src/
  canvas.py    in-memory grid model (chars + colors), snapshot/restore — pure
  manager.py   CanvasManager: identities, roster, broadcast, message handling
  app.py       FastAPI app: GET / , GET /health , WS /ws , static mount
static/
  index.html   page shell + toolbar
  style.css    dark GitHub-style theme
  app.js       WebSocket client, grid rendering, input, remote cursors
main.py        uvicorn launcher with --host/--port/--width/--height
tests/         27 tests (canvas, manager w/ fake sockets, FastAPI WS integration)
```

The manager is deliberately decoupled from FastAPI: a "client" is anything with
an async `send_json()`, which makes the broadcast logic unit-testable with fake
sockets while the same code runs against real WebSockets in production.

## Quick start

```bash
uv sync
uv run python main.py            # http://localhost:8000
# custom grid:
uv run python main.py --port 8080 --width 100 --height 40
```

Open the URL in two browser windows and draw — changes appear in both instantly.

## Sample run (verified)

```
$ uv run python main.py --port 8123 --width 30 --height 8
Collaborative ASCII Canvas on http://0.0.0.0:8123 (30x8)

# two WebSocket clients connect:
A identity: calm-otter | B identity: bold-otter
B received all 4 paints broadcast from A

$ curl localhost:8123/health
{"status":"ok","members":0,"painted":4,"size":[30,8]}
```

## API

| Route | Description |
|-------|-------------|
| `GET /` | the canvas web app |
| `GET /health` | JSON status: members, painted cells, size |
| `WS /ws` | real-time sync channel |

**WebSocket messages** — client→server: `paint{x,y,char,color}`, `clear`,
`cursor{x,y}`. server→client: `init{you,canvas,palette,members}`, `paint`,
`clear`, `members`, `cursor`.

## Tests

```bash
uv run pytest -q
```

27 tests cover the grid model (bounds, snapshot roundtrip), the connection
manager (identities, broadcast, cursor-excludes-sender, disconnect-preserves-state)
using fake sockets, and full FastAPI integration with the real TestClient
WebSocket — including two-client paint broadcast, clear, and roster updates.

## Why it's interesting

- A clean, correct real-time multiplayer model over WebSockets, browser-native.
- Manager/transport separation makes the hard part (sync) trivially testable.
- Zero external services, no build step — just Python + a static page.
