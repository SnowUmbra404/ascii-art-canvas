"""Distributed Collaborative ASCII Art Board — CLI.

Subcommands:
  serve   start the WebSocket canvas server
  draw    launch the Textual TUI client and connect to a server
  demo    run a headless two-client demo proving real-time state sync
  stamp   import an image (or text banner) onto the shared board as ASCII
"""

from __future__ import annotations

import argparse
import asyncio
import logging


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Collaborative ASCII Art Board")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_serve = sub.add_parser("serve", help="start the canvas server")
    p_serve.add_argument("--host", default="0.0.0.0")
    p_serve.add_argument("--port", type=int, default=8765)
    p_serve.add_argument("--width", type=int, default=80)
    p_serve.add_argument("--height", type=int, default=24)

    p_draw = sub.add_parser("draw", help="launch the TUI client")
    p_draw.add_argument("--uri", default="ws://localhost:8765")
    p_draw.add_argument("--name", default="anon")

    sub.add_parser("demo", help="run the headless sync demo")

    p_stamp = sub.add_parser("stamp", help="paint an image/text banner onto the board")
    p_stamp.add_argument("image", nargs="?", help="path to an image file")
    p_stamp.add_argument("--text", help="render a text banner instead of an image")
    p_stamp.add_argument("--uri", default="ws://localhost:8765")
    p_stamp.add_argument("--name", default="stamper")
    p_stamp.add_argument("--at", default="0,0", help="top-left row,col on the board")
    p_stamp.add_argument("--width", type=int, default=60, help="image width in cells")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    if args.cmd == "serve":
        from src.server import serve
        asyncio.run(serve(args.host, args.port, args.width, args.height))
        return 0

    if args.cmd == "draw":
        from src.tui import BoardApp
        BoardApp(args.uri, args.name).run()
        return 0

    if args.cmd == "demo":
        from src.demo import main as demo_main
        return demo_main()

    if args.cmd == "stamp":
        return _run_stamp(args)

    return 1


async def _stamp(args) -> int:
    from src.asciiart import image_to_cells, text_to_cells
    from src.client import BoardClient

    if args.text:
        cells = text_to_cells(args.text)
    elif args.image:
        cells = image_to_cells(args.image, width=args.width)
    else:
        print("stamp: provide an image path or --text")
        return 2
    at_r, at_c = (int(v) for v in args.at.split(","))

    client = BoardClient(args.name)
    await client.connect(args.uri)
    asyncio.create_task(client.listen())
    await client.wait_ready()
    w, h = client.canvas.width, client.canvas.height
    painted = 0
    for (r, c, ch, color) in cells:
        x, y = at_c + c, at_r + r
        if 0 <= x < w and 0 <= y < h:
            await client.paint(x, y, ch, color)
            painted += 1
    await asyncio.sleep(0.3)
    await client.close()
    print(f"stamped {painted} cells onto the board at {args.at}")
    return 0


def _run_stamp(args) -> int:
    return asyncio.run(_stamp(args))


if __name__ == "__main__":
    raise SystemExit(main())
