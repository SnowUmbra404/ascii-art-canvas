# ASCII Art Canvas

Real-time collaborative ASCII art with **two independent UIs**: browser-based web and terminal-native TUI. Both connect to the same WebSocket server and stay perfectly in sync.

## Two frontends, one canvas

### `/web` — Browser-based collaborative canvas

Open the page in multiple browser tabs (or share on a LAN) and paint together. Named, color-coded cursors show where others are. Built with **FastAPI + WebSockets** (Python backend, plain-JS frontend).

**Quick start:**
```bash
cd web
uv sync
uv run python main.py                    # http://localhost:8000
uv run python main.py --width 100 --height 40  # custom size
```

**Features:**
- Live presence (named identities, color-coded users)
- Remote cursors for every collaborator
- 10-color palette, single-character brush
- Late joiners get full canvas instantly
- Drag-to-paint, click for single cells

### `/terminal` — Terminal TUI collaborative canvas

Run a WebSocket server, then connect multiple terminal clients. Draw with mouse (or keyboard), import images as ASCII, see all changes live. Built with **asyncio WebSockets** + **Textual TUI**.

**Quick start:**
```bash
cd terminal

# Terminal 1: start the server
uv sync
uv run python main.py serve --port 8765

# Terminal 2+ : connect drawing clients
uv run python main.py draw --uri ws://localhost:8765 --name alice
uv run python main.py draw --uri ws://localhost:8765 --name bob
```

**Features:**
- Mouse click-and-drag painting
- `1-0` to pick color, any key to set brush character, `c` to clear, `q` to quit
- Import images or text as ASCII: `uv run python main.py stamp moon.png --at 2,4 --width 38`
- Headless demo: `uv run python main.py demo`
- Authoritative server ensures all clients converge

## Architecture

Both UIs speak the same WebSocket protocol and sync to an authoritative canvas server. Pick whichever interface fits your workflow — they interoperate seamlessly.

| Component | Tech | Role |
|-----------|------|------|
| **Web server** | FastAPI + uvicorn | HTTP/WebSocket endpoint, in-memory canvas |
| **Web client** | Vanilla JS | Browser rendering + WebSocket sync |
| **Terminal server** | asyncio + websockets | Authoritative server, broadcasts to all clients |
| **Terminal client** | Textual TUI + asyncio | Terminal UI, mirrors the remote canvas |

The canvas model (grid of colored cells) is replicated on every client. The server is the source of truth; clients apply incoming paint ops and stay in sync regardless of message ordering.

## Running both together

Start either server, then mix-and-match clients:

```bash
# Terminal 1: Start the terminal server (or just run the web server — it has its own)
cd terminal && uv run python main.py serve --port 8765 &

# Terminal 2: Web UI on localhost:8000
cd web && uv run python main.py &

# Terminal 3+: Terminal clients connect to the same server
cd terminal && uv run python main.py draw --uri ws://localhost:8765 --name alice
```

All three UIs (web page + any terminal clients) paint to the same canvas and see each other's brushstrokes in real time.

## Testing

Each subproject has its own test suite (canvas model, protocol, server integration, UI driven headlessly):

```bash
cd web && uv run pytest -q      # 27 tests
cd terminal && uv run pytest -q # 39 tests
```
