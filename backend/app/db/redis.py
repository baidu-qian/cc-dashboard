from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import redis.asyncio as aioredis

from app.config import settings
from app.core.event_bus import EventBus, EventType, event_bus


class RedisStateManager:
    """Manages real-time agent state in Redis.

    Stores:
    - agent:{id}:status → JSON { status, summary, last_update }
    - agent:{id}:context → JSON list of recent messages
    - stats:global → JSON { total_agents, active_agents, total_tokens }
    """

    def __init__(self, redis_url: str | None = None, bus: EventBus | None = None) -> None:
        self._redis_url = redis_url or settings.redis_url
        self._redis: aioredis.Redis | None = None
        self._bus = bus or event_bus

    async def connect(self) -> None:
        self._redis = aioredis.from_url(self._redis_url, decode_responses=True)

    async def disconnect(self) -> None:
        if self._redis:
            await self._redis.close()

    @property
    def redis(self) -> aioredis.Redis:
        if self._redis is None:
            raise RuntimeError("Redis not connected. Call connect() first.")
        return self._redis

    # --- Agent Status ---

    async def set_agent_status(
        self, agent_id: UUID, status: str, summary: str = ""
    ) -> None:
        data = {
            "status": status,
            "summary": summary,
            "last_update": datetime.now(timezone.utc).isoformat(),
        }
        await self.redis.set(f"agent:{agent_id}:status", json.dumps(data))

    async def get_agent_status(self, agent_id: UUID) -> dict[str, Any] | None:
        raw = await self.redis.get(f"agent:{agent_id}:status")
        return json.loads(raw) if raw else None

    async def remove_agent_status(self, agent_id: UUID) -> None:
        await self.redis.delete(f"agent:{agent_id}:status")

    # --- Agent Context (recent messages) ---

    async def append_agent_context(
        self, agent_id: UUID, role: str, content: str, max_messages: int = 50
    ) -> None:
        key = f"agent:{agent_id}:context"
        msg = {"role": role, "content": content}
        await self.redis.lpush(key, json.dumps(msg))
        # Trim to max_messages
        await self.redis.ltrim(key, 0, max_messages - 1)

    async def get_agent_context(self, agent_id: UUID, limit: int = 20) -> list[dict]:
        key = f"agent:{agent_id}:context"
        raw_list = await self.redis.lrange(key, 0, limit - 1)
        return [json.loads(item) for item in raw_list]

    async def clear_agent_context(self, agent_id: UUID) -> None:
        await self.redis.delete(f"agent:{agent_id}:context")

    # --- Global Stats ---

    async def update_global_stats(
        self, total_agents: int, active_agents: int, total_tokens: int
    ) -> None:
        data = {
            "total_agents": total_agents,
            "active_agents": active_agents,
            "total_tokens": total_tokens,
        }
        await self.redis.set("stats:global", json.dumps(data))

    async def get_global_stats(self) -> dict[str, Any] | None:
        raw = await self.redis.get("stats:global")
        return json.loads(raw) if raw else None


# Global singleton
redis_state = RedisStateManager()
