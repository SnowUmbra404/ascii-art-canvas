"""Distributed Collaborative ASCII Art Board — CLI.

Subcommands:
  serve   start the WebSocket canvas server
  draw    launch the Textual TUI client and connect to a server
  demo    run a headless two-client demo proving real-time state sync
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

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
