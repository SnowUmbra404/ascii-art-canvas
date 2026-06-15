"""Run the collaborative ASCII canvas server with uvicorn."""

from __future__ import annotations

import argparse

import uvicorn

from src.app import create_app


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Collaborative ASCII Canvas server")
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--width", type=int, default=60)
    p.add_argument("--height", type=int, default=30)
    args = p.parse_args(argv)

    app = create_app(width=args.width, height=args.height)
    print(f"Collaborative ASCII Canvas on http://{args.host}:{args.port}  "
          f"({args.width}x{args.height})")
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
