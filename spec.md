# Project Idea: Real-time Collaborative ASCII Art Canvas

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** Build a web-based, real-time collaborative ASCII art canvas where multiple users can paint using ASCII characters in a shared browser view.

**Architecture:** 
- Backend: Python (FastAPI) with WebSockets for real-time state synchronization.
- Frontend: Plain JavaScript (no framework) for rendering the grid.
- State: In-memory grid representation on the server, broadcasted to clients on change.

**Tech Stack:** Python, FastAPI, WebSockets, JavaScript, HTML5/CSS3.

---

### Task 1: Initialize Project Structure

**Objective:** Setup basic project directory and files.

**Files:**
- Create: `/opt/data/primary/workspace/server.py`
- Create: `/opt/data/primary/workspace/index.html`
- Create: `/opt/data/primary/workspace/requirements.txt`

**Step 1: Create requirements**
```
fastapi
uvicorn
```

**Step 2: Create server skeleton**
```python
from fastapi import FastAPI, WebSocket
app = FastAPI()

@app.get("/")
async def get():
    return {"message": "Collaborative ASCII Canvas"}
```

**Step 3: Commit**
```bash
git add server.py index.html requirements.txt
git commit -m "chore: initialize project structure"
```

### Task 2: Implement WebSocket Connection

**Objective:** Establish basic WebSocket connection between client and server.

**Files:**
- Modify: `/opt/data/primary/workspace/server.py`
- Modify: `/opt/data/primary/workspace/index.html`
- Test: `/opt/data/primary/workspace/test_ws.py`

**Step 1: Write test (requires async client)**
```python
import pytest
from fastapi.testclient import TestClient
from server import app

client = TestClient(app)

def test_websocket_connection():
    with client.websocket_connect("/ws") as websocket:
        data = websocket.receive_text()
        assert data == "connected"
```

**Step 2: Run test (expect fail)**

Run: `pytest test_ws.py -v`

**Step 3: Minimal Implementation**
```python
# server.py
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_text("connected")
```

**Step 4: Run test (expect pass)**
Run: `pytest test_ws.py -v`

**Step 5: Commit**
```bash
git add server.py test_ws.py
git commit -m "feat: add websocket connection"
```

## Iteration 1 (2026-06-13)
**Theme:** Watch It Get Drawn
**What this adds:**
- Server-side append-only stroke log (timestamped `paint`/`clear` events, capped ring buffer) and a `GET /replay` endpoint that streams the full canvas history as JSON, so any session can be reconstructed from scratch.
- A `/gallery/<session>.gif` render: a small offline script replays the stroke log frame-by-frame and emits an animated terminal-style ASCII GIF (monospace cells, per-author colours, a fading "ghost cursor" trail behind each painter) — a shareable time-lapse of the canvas being collaboratively drawn.
- A "▶ Replay" button in the toolbar that scrubs the live canvas through its own history client-side, with a speed slider and per-author colour highlighting.
**Share-worthy angle:** Drop a link and people watch an empty grid bloom into ASCII art keystroke-by-keystroke, with every collaborator's coloured cursor weaving through the frame — a multiplayer time-lapse in a single GIF.
