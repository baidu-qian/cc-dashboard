from __future__ import annotations

import json
import uuid
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.event_bus import Event, EventBus, EventType, event_bus

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    """Manages active WebSocket connections."""

    def __init__(self) -> None:
        self._connections: dict[UUID, WebSocket] = {}
        self._event_handler_registered = False

    async def connect(self, websocket: WebSocket, client_id: UUID) -> None:
        await websocket.accept()
        self._connections[client_id] = websocket

        # Register event bus handler on first connection
        if not self._event_handler_registered:
            event_bus.subscribe_all(self._on_event)
            self._event_handler_registered = True

    def disconnect(self, client_id: UUID) -> None:
        self._connections.pop(client_id, None)

    async def send_to(self, client_id: UUID, data: dict) -> None:
        ws = self._connections.get(client_id)
        if ws:
            try:
                await ws.send_json(data)
            except Exception:
                self.disconnect(client_id)

    async def broadcast(self, data: dict) -> None:
        disconnected = []
        for client_id, ws in self._connections.items():
            try:
                await ws.send_json(data)
            except Exception:
                disconnected.append(client_id)
        for client_id in disconnected:
            self.disconnect(client_id)

    async def _on_event(self, event: Event) -> None:
        """Handle events from the event bus and forward to WebSocket clients."""
        data = {
            "type": event.type.value,
            "agent_id": str(event.agent_id) if event.agent_id else None,
            "data": event.data,
        }
        await self.broadcast(data)


manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint for real-time updates."""
    client_id = uuid.uuid4()

    await manager.connect(websocket, client_id)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
                msg_type = msg.get("type")

                if msg_type == "user_message":
                    agent_id_str = msg.get("agent_id")
                    content = msg.get("content", "")
                    if agent_id_str:
                        await manager.send_to(
                            client_id,
                            {
                                "type": "message_received",
                                "agent_id": agent_id_str,
                                "content": content,
                            },
                        )

                elif msg_type == "ping":
                    await manager.send_to(client_id, {"type": "pong"})

            except json.JSONDecodeError:
                await manager.send_to(
                    client_id,
                    {
                        "type": "error",
                        "message": "Invalid JSON",
                    },
                )
    except WebSocketDisconnect:
        manager.disconnect(client_id)
