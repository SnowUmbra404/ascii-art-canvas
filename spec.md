# Distributed Collaborative ASCII Art Board Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** Build a real-time, multi-user ASCII art canvas where users can draw collaboratively via a WebSocket-based terminal application.

**Architecture:**
- Backend: Python `websockets` server managing shared state (the canvas).
- Frontend: Terminal-based interface using `curses` or `textual` for real-time rendering.
- State: 2D array of characters synced across all connected clients.

**Tech Stack:** Python, `websockets`, `textual` (for TUI), `asyncio`.

---

### Task 1: Initialize Project Structure
**Objective:** Set up project directories and requirements.
**Files:**
- Create: `src/main.py`
- Create: `tests/test_server.py`
- Create: `requirements.txt`

### Task 2: Implement WebSocket Server
**Objective:** Create a server that maintains a 2D canvas state and broadcasts updates.
**Files:**
- Modify: `src/server.py`
- Test: `tests/test_server.py`

### Task 3: Implement TUI Client
**Objective:** Create a terminal interface that allows drawing characters on the canvas.
**Files:**
- Modify: `src/client.py`
- Test: `tests/test_client.py`

### Task 4: Integrate Client with Server
**Objective:** Ensure client-side drawing updates the server and broadcasts to other clients.
**Files:**
- Modify: `src/main.py`

### Task 5: Edge Case - Handling Disconnections
**Objective:** Gracefully handle clients disconnecting without losing state.
**Files:**
- Modify: `src/server.py`

---
