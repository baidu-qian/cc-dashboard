from __future__ import annotations

import asyncio
from typing import Any
from uuid import UUID, uuid4

from app.core.event_bus import EventBus, Event, EventType, event_bus
from app.models import AdapterConfig, Message, ModelResponse, TokenUsage, create_adapter


class AgentState:
    IDLE = "idle"
    WORKING = "working"
    WAITING = "waiting"
    ERROR = "error"
    STOPPED = "stopped"


class Agent:
    """Core Agent class — represents a single AI agent with its own context and model adapter."""

    def __init__(
        self,
        name: str,
        model_type: str = "claude",
        model_name: str = "claude-sonnet-4-20250514",
        api_key: str = "",
        system_prompt: str = "",
        agent_id: UUID | None = None,
        bus: EventBus | None = None,
    ) -> None:
        self.id = agent_id or uuid4()
        self.name = name
        self.model_type = model_type
        self.system_prompt = system_prompt
        self.status = AgentState.IDLE
        self.summary = ""

        # Context: list of messages
        self._messages: list[Message] = []
        self._max_context_messages = 100

        # Model adapter
        config = AdapterConfig(
            model_type=model_type,
            model_name=model_name,
            api_key=api_key,
        )
        self._adapter = create_adapter(config)

        # Event bus
        self._bus = bus or event_bus

        # Control flags
        self._paused = False
        self._stopped = False

        # Sub-agents
        self._sub_agents: list[Agent] = []

        # Add system prompt to context
        if system_prompt:
            self._messages.append(Message(role="system", content=system_prompt))

    @property
    def messages(self) -> list[Message]:
        return list(self._messages)

    @property
    def sub_agents(self) -> list[Agent]:
        return list(self._sub_agents)

    @property
    def is_active(self) -> bool:
        return self.status not in (AgentState.STOPPED,)

    async def _set_status(self, status: str, summary: str = "") -> None:
        self.status = status
        self.summary = summary
        await self._bus.publish_agent_status(self.id, status, summary)

    async def chat(self, user_message: str, **kwargs: Any) -> str:
        """Send a user message and get a response."""
        if self._stopped:
            raise RuntimeError(f"Agent {self.name} is stopped")

        self._messages.append(Message(role="user", content=user_message))
        await self._set_status(AgentState.WORKING, f"Processing: {user_message[:50]}...")

        try:
            response: ModelResponse = await self._adapter.chat(self._messages, **kwargs)
            self._messages.append(Message(role="assistant", content=response.content))

            # Trim context if needed
            self._trim_context()

            # Publish message event
            await self._bus.publish_agent_message(
                self.id, response.content, is_streaming=False,
                tokens=response.usage.total_tokens,
            )

            await self._set_status(AgentState.IDLE, "Ready")
            return response.content

        except Exception as e:
            await self._set_status(AgentState.ERROR, f"Error: {str(e)[:100]}")
            raise

    async def stream_chat(self, user_message: str, **kwargs: Any):
        """Stream a response token by token."""
        if self._stopped:
            raise RuntimeError(f"Agent {self.name} is stopped")

        self._messages.append(Message(role="user", content=user_message))
        await self._set_status(AgentState.WORKING, f"Streaming: {user_message[:50]}...")

        collected: list[str] = []

        try:
            async for token in self._adapter.stream(self._messages, **kwargs):
                collected.append(token)
                await self._bus.publish_agent_message(
                    self.id, token, is_streaming=True,
                )
                yield token

                # Check for pause/stop
                while self._paused:
                    await asyncio.sleep(0.1)
                if self._stopped:
                    break

            # Add complete response to context
            full_response = "".join(collected)
            self._messages.append(Message(role="assistant", content=full_response))
            self._trim_context()

            await self._set_status(AgentState.IDLE, "Ready")

        except Exception as e:
            await self._set_status(AgentState.ERROR, f"Error: {str(e)[:100]}")
            raise

    async def pause(self) -> None:
        self._paused = True
        await self._set_status(AgentState.WAITING, "Paused")

    async def resume(self) -> None:
        self._paused = False
        await self._set_status(AgentState.IDLE, "Resumed")

    async def stop(self) -> None:
        self._stopped = True
        self._paused = False
        await self._set_status(AgentState.STOPPED, "Stopped")

    def get_token_usage(self) -> TokenUsage:
        return self._adapter.get_token_usage()

    def _trim_context(self) -> None:
        """Trim context to max messages, keeping system prompt."""
        if len(self._messages) <= self._max_context_messages:
            return
        # Keep system prompt (first message if it's system)
        system = [m for m in self._messages if m.role == "system"]
        non_system = [m for m in self._messages if m.role != "system"]
        # Keep the most recent non-system messages
        excess = len(non_system) - (self._max_context_messages - len(system))
        if excess > 0:
            non_system = non_system[excess:]
        self._messages = system + non_system


class AgentManager:
    """Manages all agents in the system."""

    def __init__(self, bus: EventBus | None = None) -> None:
        self._agents: dict[UUID, Agent] = {}
        self._bus = bus or event_bus

    async def create_agent(
        self,
        name: str,
        model_type: str = "claude",
        model_name: str = "claude-sonnet-4-20250514",
        api_key: str = "",
        system_prompt: str = "",
    ) -> Agent:
        agent = Agent(
            name=name,
            model_type=model_type,
            model_name=model_name,
            api_key=api_key,
            system_prompt=system_prompt,
            bus=self._bus,
        )
        self._agents[agent.id] = agent
        await self._bus.publish(
            Event(
                type=EventType.AGENT_CREATED,
                agent_id=agent.id,
                data={"name": name, "model_type": model_type},
            )
        )
        return agent

    def get_agent(self, agent_id: UUID) -> Agent | None:
        return self._agents.get(agent_id)

    def list_agents(self) -> list[Agent]:
        return list(self._agents.values())

    async def destroy_agent(self, agent_id: UUID) -> bool:
        agent = self._agents.pop(agent_id, None)
        if agent:
            await agent.stop()
            await self._bus.publish(
                Event(
                    type=EventType.AGENT_DESTROYED,
                    agent_id=agent_id,
                    data={"name": agent.name},
                )
            )
            return True
        return False


# Global singleton
agent_manager = AgentManager()
