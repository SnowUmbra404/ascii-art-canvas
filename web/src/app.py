"""FastAPI application: serves the frontend and the WebSocket sync endpoint."""

from __future__ import annotations

import os

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.manager import CanvasManager

_STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "static")


def create_app(width: int = 60, height: int = 30) -> FastAPI:
    app = FastAPI(title="Collaborative ASCII Canvas")
    manager = CanvasManager(width=width, height=height)
    app.state.manager = manager

    app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(os.path.join(_STATIC_DIR, "index.html"))

    @app.get("/health")
    async def health() -> dict:
        return {
            "status": "ok",
            "members": len(manager.members),
            "painted": manager.canvas.painted_count(),
            "size": [manager.canvas.width, manager.canvas.height],
        }

    @app.websocket("/ws")
    async def ws(websocket: WebSocket) -> None:
        await websocket.accept()
        await manager.connect(websocket)
        try:
            while True:
                msg = await websocket.receive_json()
                await manager.handle(websocket, msg)
        except WebSocketDisconnect:
            pass
        finally:
            await manager.disconnect(websocket)

    return app


app = create_app()
