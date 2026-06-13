# Distributed Collaborative ASCII Art Board

A real-time, multi-user ASCII drawing canvas. Run a WebSocket server, then have
several people connect from their terminals and draw together — every stroke is
broadcast and the shared canvas stays in sync across everyone.

```
+----------------------------------------+
|                                        |
|  #   # #   #                @@ @@      |   alice drew "HI" (cyan)
|  #   # #   #               @@@@@@@     |   bob drew a heart (red)
|  ##### #   #               @@@@@@@     |
|  #   # #   #                @@@@@      |   both canvases converged:
|  #   #  ###                  @@@       |   51 painted cells each
|                               @        |
+----------------------------------------+
```

## Drop an image, paint it in ASCII

`stamp` turns any image (or a text banner) into ASCII and paints it onto the shared
board through the **real `paint` protocol** — so it materializes live on every
connected terminal at once, converging like any other strokes:

```bash
uv run python main.py stamp moon.png --at 2,4 --width 38   # image -> ASCII, synced
uv run python main.py stamp --text "GG"                    # giant text banner
```

```
                 ..
             :=**=.
          .=#%%*.
        .+#%%%*
       .#%%%%#.
      .#%%%%%=                a brightness ramp ( .:-=+*#%@) maps dark
      *%%%%%%:                pixels to dense glyphs; each cell is tinted
     :%%%%%%%:                to the nearest of the board's 10 colours,
     :%%%%%%%#.               then sent as ordinary paint ops — no protocol
      *%%%%%%%*.              change, so it syncs to everyone instantly.
       :#%%%%%%%#=.
        .*%%%%%%%%#+-.       ..
          :+#%%%%%%%%##*++++=-
            .-+*##%%%%%##+=:
                ..::::..
```

## Features

- **Authoritative server** holds the single source-of-truth canvas; clients mirror it.
- **Real-time broadcast** — paints, clears, and cursors propagate to all clients.
- **Late joiners get full state** — connect any time and instantly see the artwork.
- **Graceful disconnects** — leaving never loses canvas state; presence updates live.
- **Textual TUI** — mouse to paint (click & drag), number keys for colour, any key
  sets the brush character, `c` clears for everyone.
- **10-colour palette**, per-cell colour, live online-users list.

## Architecture

```
src/
  canvas.py    Canvas model — 2D grid of coloured Cells (pure, authoritative state)
  protocol.py  JSON wire protocol: join / paint / clear / cursor / state / presence
  server.py    asyncio websockets server — holds canvas, broadcasts, handles joins/leaves
  client.py    transport-agnostic BoardClient that mirrors the canvas locally
  tui.py       Textual app — mouse/keyboard drawing UI
  demo.py      headless two-client demo proving convergence
main.py        CLI: serve | draw | demo | stamp
  src/asciiart.py  image/text -> ASCII paint cells (brightness ramp + palette tint)
tests/         39 tests (canvas, protocol, server integration, headless TUI)
```

The server never trusts a client's view — it applies each `paint` to its own
canvas and rebroadcasts, so all clients converge regardless of message ordering.

## Quick start

```bash
uv sync

# 1) Start the server (in one terminal)
uv run python main.py serve --port 8765

# 2) Connect a drawing client (in each other terminal)
uv run python main.py draw --uri ws://localhost:8765 --name alice
uv run python main.py draw --uri ws://localhost:8765 --name bob
```

In the TUI: **click/drag** to paint · **1-0** pick a colour · **any key** sets the
brush char · **c** clears · **q** quits.

## Headless demo (no interactive terminal needed)

```bash
uv run python main.py demo
```

Spins up a server, connects two automated clients ("alice" and "bob"), has each
draw a sprite, and prints the shared canvas plus a convergence check:

```
Users online: alice, bob
Alice sees 51 painted cells, Bob sees 51
Canvases converged: True
```

## CLI

```
serve   --host --port --width --height     start the canvas server
draw    --uri --name                        launch the Textual TUI client
demo                                         run the headless sync demo
stamp   <image> | --text T --at R,C --width N --uri   import as ASCII onto the board
```

## Tests

```bash
uv run pytest -q
```

39 tests cover the canvas model (bounds, serialization, painted-count), the wire
protocol (encode/decode, validation), full server-client integration
(broadcast, late-joiner state sync, clear, disconnect-preserves-state), the
Textual UI driven headlessly against a live server, and the **image→ASCII import**
(**monotonic brightness ramp — black→`@`, white→blank — nearest-palette tinting, a
text banner, and a stamped image converging through the real server to a second
client**).

## Why it's interesting

- A correct, authoritative real-time sync model — the kind of problem behind
  collaborative editors — distilled to a clean, readable core.
- Works fully offline on any machine; no external services.
- The same `BoardClient` powers the interactive TUI, the automated demo, and the
  tests — one coherent abstraction across all three.
