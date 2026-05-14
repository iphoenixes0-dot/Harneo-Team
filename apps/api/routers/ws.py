"""WebSocket endpoint — broadcasts real-time deal events to connected dashboards."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.discard(ws) if hasattr(self._connections, "discard") else None
        if ws in self._connections:
            self._connections.remove(ws)

    async def broadcast(self, payload: dict) -> None:
        dead: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_text(json.dumps(payload))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


@router.websocket("/ws/feed")
async def deal_feed(ws: WebSocket) -> None:
    """Connect to receive live deal events as JSON messages."""
    await manager.connect(ws)
    try:
        while True:
            # Keep-alive ping every 30s; client messages are ignored
            await asyncio.sleep(30)
            await ws.send_text(json.dumps({"type": "ping", "ts": datetime.now(timezone.utc).isoformat()}))
    except WebSocketDisconnect:
        manager.disconnect(ws)


async def emit_event(event_type: str, deal_id: str, actor: str, detail: str) -> None:
    """Call from deal_service or pipeline hooks to push events to the feed."""
    await manager.broadcast({
        "type": "deal_event",
        "event_type": event_type,
        "deal_id": deal_id,
        "actor": actor,
        "detail": detail,
        "ts": datetime.now(timezone.utc).isoformat(),
    })
