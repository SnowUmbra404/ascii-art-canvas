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

## Iteration 1 (2026-06-13)
**Theme:** The Collaborative Time-Lapse

**Why this iteration:** The sync engine works and converges, but the project is rated low
because it's "centralized & simple" and — more importantly for sharing — *invisible*: to
experience it you must start a server and open several terminals, and the only standalone
proof is one static text canvas. There's nothing that captures the actual delight of the
thing: multiple people scribbling at once and a picture emerging in real time. The single
highest-leverage add is a **time-lapse GIF of a live collaborative session** — the canvas
filling in stroke-by-stroke with several colored cursors — which turns a "you had to be
there" demo into a postable clip.

**What this adds:**
- **A `viz` / `gif` command** that runs a scripted **multi-artist jam** headlessly through
  the real server and renders it to an animated GIF:
  - spin up the authoritative server and connect ~3–4 automated `BoardClient`s, each an
    "artist" painting a different sprite (reuse the existing "HI"/heart sprites + a couple
    more) on the shared canvas, their paints **interleaved** so strokes land in turns;
  - capture the server canvas after each batch of paints as a frame;
  - render frames with Pillow: colored cells on a dark board, each artist's **live cursor**
    in their color, a small **presence list** ("alice ● bob ● carol") in the corner, and a
    final hold frame of the completed piece.
- Because every frame is the *real* server canvas, the GIF also visibly demonstrates the
  headline property: independent clients' strokes converge into one consistent image.

**Implementation notes (keep it lean — drive the REAL stack, don't fake frames):**
- Build on `demo.py`'s pattern (it already wires a server + two automated clients). Generalize
  it to N scripted artists and snapshot `server`/`canvas` state per step. The frames MUST come
  from the authoritative canvas so the animation can't drift from the sync logic.
- New `src/render.py` using **Pillow** (add to deps — portfolio's standard GIF tool): map the
  `Canvas` grid of colored `Cell`s to an image (monospace glyphs or simple filled blocks),
  one accent color per artist for cursors. Reuse the 10-color palette already in the protocol.
- Add `viz` to `main.py` (`--out out/jam.gif`, `--artists N`); leave serve/draw/demo untouched.
- Keep the canvas small (the default 80×24 is fine) and cap frames so the GIF stays ~1MB.

**Testing (deterministic, offline, no interactive terminal):**
- `test_viz_converges`: after the scripted jam, all client mirrors equal the server canvas
  and the painted-cell count matches the sum of the artists' strokes (proves truthful sync).
- `test_gif_export`: `viz` writes a valid multi-frame GIF (PIL opens it, frames > 1,
  non-trivial size).
- Keep all 34 existing tests green.

**Share-worthy angle:** A time-lapse GIF where three terminal "artists" scribble at once and
a colored ASCII picture assembles itself in real time — captioned "real-time collaborative
drawing in the terminal, every stroke synced through one authoritative server" — the kind of
clip that makes people want to open a tab and join.

---

## Iteration 2 (2026-06-14)
**Theme:** Open a Tab and Join

**Why this iteration:** Iteration 1's share angle literally ends "…makes people want to open a tab and
join" — but right now you *can't*: joining requires cloning the repo, running `uv`, and launching a
terminal TUI. That friction kills the one thing that makes a collaborative toy spread: a friend clicks a
link and is instantly drawing with you. The server already speaks a clean JSON protocol over WebSockets;
the missing piece is a **zero-install browser client**. This is the highest-leverage step from "neat
demo" to "send this URL to three friends and draw together."

**What this adds:**
- A **single-file browser client** (`web/index.html`, vanilla JS — no framework, no build step) served by
  the existing server on the **same port**: it opens a WebSocket, speaks the *existing* protocol
  (`join`/`paint`/`clear`/`cursor`/`state`/`presence`), and renders the live canvas to an HTML `<canvas>`
  (or CSS grid) with the project's 10-colour palette.
- **Paint + presence in the browser:** click-and-drag to paint, number keys / swatch row to pick colour,
  a character input for the brush glyph, `c` to clear — mirroring the TUI. Other artists' cursors and the
  live online-users list render exactly like the terminal client, so terminal and browser users share one
  board seamlessly.
- **Shareable URL:** `serve` prints `http://<host>:<port>/` to open; opening it is the entire join flow.

**Implementation notes (keep it lean — reuse the protocol and the existing server):**
- Serve the static page from the **same `websockets.serve`** via its `process_request` hook (return the
  HTML for `GET /`, otherwise fall through to the WebSocket upgrade) — no second server, no new dependency.
  Read `web/index.html` from disk (small) and return it with `text/html`.
- The browser client must use the **unmodified** JSON protocol so terminal and web clients interoperate;
  do NOT change `canvas.py`/`protocol.py`/`client.py` semantics. The `BoardClient` logic maps 1:1 to a few
  dozen lines of JS (apply `state`, apply `paint`, update presence) — keep it minimal and dependency-free.
- Add a thin `--no-web` escape hatch if needed, but default `serve` to also serve the page. Leave
  `draw`/`demo`/`viz` untouched.

**Testing (deterministic, offline, no real browser):**
- `test_http_serves_index`: a `GET /` request to the server's `process_request` returns HTTP 200 with
  `text/html` and the page body contains the WebSocket bootstrap (so the route works in CI without a browser).
- `test_ws_still_upgrades`: a normal WebSocket connection on the same port still joins and receives `state`
  (serving HTML didn't break the socket path).
- `test_protocol_unchanged`: the message shapes the browser relies on (`paint`, `state`, `presence`) match
  the current protocol constants/fields (guards interop). Keep all 34 existing tests green.

**Share-worthy angle:** Run one command, send a link, and **three friends draw ASCII art together in their
browsers** — no install, terminal and web users on the same live canvas — the "open a tab and join" promise
finally real, still backed by one authoritative server.

---

## Iteration 3 (2026-06-14)
**Theme:** Drop an Image, Paint It in ASCII

**Why this iteration:** Iteration 1 made sessions shareable (time-lapse GIF); Iteration 2 made joining
frictionless (browser client). But the *creative payload* is still just freehand cells — the canvas can
only ever hold what someone hand-draws. The single biggest fun/wow upgrade for a collaborative ASCII board
is **importing an image**: drop in a photo or logo and watch it materialize as ASCII art on the shared
canvas, **synced live to everyone**. It instantly raises the ceiling of what the board can make, it's a
classic crowd-pleaser ("turn this photo into ASCII"), and it needs **no protocol change** — the import just
emits the same `paint` ops the server already broadcasts, so it converges like any other strokes.

**What this adds:**
- An **image→ASCII stamp** (`stamp <image> [--at R,C] [--width N] [--uri ...]`): load an image, convert to a
  grayscale brightness map, downsample to an `N`-cell-wide block, map each cell's brightness through a
  glyph ramp (` .:-=+*#%@`), optionally tint each cell to the nearest of the board's **10-colour palette**,
  and paint the whole block onto the shared canvas via the existing `BoardClient` — so it appears for every
  connected terminal *and* browser user at once.
- **Text banners for free** (same pipeline): `stamp --text "GG" --font big` rasterizes block-letters into
  the same cell grid (reuse the demo's sprite idea), so you can drop a word as giant ASCII.
- **Browser drag-and-drop**: dropping an image file on the web canvas runs the same conversion (client-side
  to grayscale cells) and sends the paint ops — zero-install image import.

**Implementation notes (keep it lean — emit existing paint ops, don't touch the protocol):**
- New `src/asciiart.py`: `image_to_cells(path_or_bytes, width, palette) -> list[(r,c,char,colour)]` using
  **Pillow** (the GIF renderer from Iteration 1 already pulls it in; otherwise add it). Pure transform —
  returns paint instructions; it does not talk to the network itself.
- A thin `stamp` command in `main.py` connects a `BoardClient` (reuse it as-is), clamps the block to the
  canvas bounds at `--at`, and sends the cells as normal `paint` messages. Do NOT change
  `canvas.py`/`protocol.py`/`server.py`/`client.py` semantics — this is a producer of existing ops.
- Glyph ramp + nearest-palette mapping are small pure functions (easy to unit-test). Cap import width so a
  huge image can't flood the board (downsample; warn if clipped).

**Testing (deterministic, offline):**
- `test_brightness_ramp_monotonic`: darker cells map to denser ramp glyphs (a black tile → `@`, white → ` `),
  and `image_to_cells` on a known 2×2 gradient yields the expected chars.
- `test_stamp_paints_and_syncs`: stamping a tiny image onto a headless server produces the right number of
  `paint` ops, every painted cell lands within bounds, and a second client converges to the same canvas
  (reuse the Iteration-1 convergence harness) — proving import goes through the real sync path.
- `test_text_banner`: `--text "A"` produces a non-empty cell block in the letter's shape. Keep all 34
  existing tests + Iteration 1–2 tests green.

**Share-worthy angle:** Drag a photo onto the board and watch it **rain down as ASCII art onto a canvas your
friends are drawing on in real time** — image-to-ASCII import that syncs to every terminal and browser at
once, no protocol changes, one authoritative server.

---

## Iteration 4 (2026-06-14)
**Theme:** Bots That Draw With You

**Why this iteration:** Every painter so far is a human (TUI/browser) or an importer. The board feels alive
the moment *something else* is drawing too. Adding **generative bots** — autonomous clients that paint
through the real server alongside people — is fun, lean, and uniquely shows off the architecture: a bot is
*just another `BoardClient`*, so it proves the protocol welcomes any participant (human, image importer, or
algorithm) on one shared canvas. "Open the board and a Game of Life is breathing in the corner while you
draw" is an instant, delightful share — and humans perturbing a live cellular automaton is its own toy.

**What this adds:**
- A **`bot` command** (`bot --kind life|walker|bounce --uri ... [--region r,c,h,w]`) that connects a
  `BoardClient` and paints on a timer, syncing to all humans/browsers live:
  - **`life`** — Conway's Game of Life running on a region of the *shared* canvas: read current cells, compute
    the next generation, paint it. Humans drawing into the region perturb the simulation in real time.
  - **`walker`** — a colourful random-walk "snake" that wanders and trails colour (palette cycles).
  - **`bounce`** — a DVD-logo-style sprite bouncing off the canvas edges.
- Bots respect the canvas bounds and the 10-colour palette, and show up in the **presence list** (e.g.
  "● life-bot") like any client, so you can see who/what is on the board.
- A bundled **`demo --bots`** that spins up the server + a couple of bots so a screen-recording shows the
  board coming alive on its own.

**Implementation notes (keep it lean — a bot IS a client):**
- New `src/bots.py`: each bot is a small loop over a `BoardClient` (reuse it unchanged) emitting `paint`
  messages; `life` reads the canvas via the client's mirror to compute neighbours. Do NOT change
  `canvas.py`/`protocol.py`/`server.py`/`client.py` — bots are ordinary producers of existing `paint` ops.
- Conway step: a pure `next_generation(cells, region) -> [(r,c,alive)]` helper (deterministic, unit-testable
  in isolation) — standard B3/S23 rules over the region; map alive→a glyph/colour, dead→blank.
- Add `bot` and `demo --bots` to `main.py`; throttle paint rate so bots don't flood the server (cap ops/sec).
  Leave `serve`/`draw`/`demo`/`viz`/`stamp` untouched.

**Testing (deterministic, offline):**
- `test_life_blinker`: `next_generation` turns a blinker (3-in-a-row) into its vertical phase and back —
  classic Conway correctness, no network needed.
- `test_bot_paints_and_syncs`: a `walker`/`life` bot connected to a headless server emits valid in-bounds
  `paint` ops and a second client converges to the same canvas (reuse the convergence harness).
- `test_bot_in_presence`: a connected bot appears in the server's presence/online-users list. Keep all 34
  existing tests + Iteration 1–3 tests green.

**Share-worthy angle:** Open the board and **a Game of Life breathes in one corner while a colour-trailing
bot snakes across it** — autonomous drawers sharing the exact same live canvas as you, each just another
client of one authoritative server, and you can reach in and disturb the simulation by hand.
