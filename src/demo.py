"""Headless demo: spin up a server, connect two clients, draw collaboratively,
and prove that state converges across both — printing the shared canvas.

This is what `python main.py demo` runs, and it doubles as a smoke test for the
whole stack without needing an interactive terminal.
"""

from __future__ import annotations

import asyncio

from src.server import serve
from src.client import BoardClient

# Two small ASCII sprites drawn by two different "users".
HELLO = [
    "#   # #   #",
    "#   # #   #",
    "##### #   #",
    "#   # #   #",
    "#   #  ###  ",
]
HEART = [
    " ## ## ",
    "#######",
    "#######",
    " ##### ",
    "  ###  ",
    "   #   ",
]


def _stamp(rows, ox, oy, char, color):
    cells = []
    for dy, line in enumerate(rows):
        for dx, ch in enumerate(line):
            if ch != " ":
                cells.append((ox + dx, oy + dy, char, color))
    return cells


async def run_demo(port: int = 8799) -> dict:
    stop = asyncio.get_event_loop().create_future()
    server_task = asyncio.create_task(
        serve(host="127.0.0.1", port=port, width=40, height=14, stop=stop))
    await asyncio.sleep(0.3)

    uri = f"ws://127.0.0.1:{port}"
    alice = BoardClient("alice")
    bob = BoardClient("bob")
    await alice.connect(uri)
    await bob.connect(uri)
    asyncio.create_task(alice.listen())
    asyncio.create_task(bob.listen())
    await alice.wait_ready()
    await bob.wait_ready()

    # Alice draws "HI" on the left in cyan; Bob draws a heart on the right in red.
    for x, y, ch, col in _stamp(HELLO, 2, 3, "#", "cyan"):
        await alice.paint(x, y, ch, col)
    for x, y, ch, col in _stamp(HEART, 28, 3, "@", "red"):
        await bob.paint(x, y, ch, col)

    await asyncio.sleep(0.4)  # let broadcasts settle

    result = {
        "alice_painted": alice.canvas.painted_count(),
        "bob_painted": bob.canvas.painted_count(),
        "converged": alice.canvas.to_rows() == bob.canvas.to_rows(),
        "users": sorted(alice.users),
        "rows": alice.canvas.to_rows(),
    }

    await alice.close()
    await bob.close()
    stop.set_result(None)
    await server_task
    return result


def main() -> int:
    result = asyncio.run(run_demo())
    print("Collaborative ASCII Board — headless demo")
    print(f"Users online: {', '.join(result['users'])}")
    print(f"Alice sees {result['alice_painted']} painted cells, "
          f"Bob sees {result['bob_painted']}")
    print(f"Canvases converged: {result['converged']}")
    print("+" + "-" * 40 + "+")
    for row in result["rows"]:
        print("|" + row + "|")
    print("+" + "-" * 40 + "+")
    return 0 if result["converged"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
