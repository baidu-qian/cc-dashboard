"""Tests for the Agent Runtime: Agent and AgentManager (mocked model adapter, no real API calls)."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest

from app.core.agent import Agent, AgentManager, AgentState
from app.core.event_bus import EventBus
from app.models.adapter import AdapterConfig, Message, ModelResponse, TokenUsage


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def bus():
    """Fresh EventBus with no subscribers so publishes are no-ops."""
    return EventBus()


@pytest.fixture
def mock_adapter():
    """Return a mock that satisfies the ModelAdapter protocol."""
    adapter = MagicMock()
    adapter.chat = AsyncMock(
        return_value=ModelResponse(
            content="mock reply",
            usage=TokenUsage(prompt_tokens=5, completion_tokens=3, total_tokens=8),
            model="claude-sonnet-4-20250514",
        )
    )
    adapter.get_token_usage.return_value = TokenUsage(
        prompt_tokens=5, completion_tokens=3, total_tokens=8
    )
    return adapter


# Patch create_adapter so no real Anthropic client is built
@pytest.fixture(autouse=True)
def _patch_create_adapter(mock_adapter):
    with patch("app.core.agent.create_adapter", return_value=mock_adapter):
        yield


# ---------------------------------------------------------------------------
# Agent creation
# ---------------------------------------------------------------------------


def test_agent_creation_defaults(bus: EventBus):
    agent = Agent(name="TestAgent", bus=bus)
    assert isinstance(agent.id, UUID)
    assert agent.name == "TestAgent"
    assert agent.status == AgentState.IDLE
    assert agent.messages == []


def test_agent_creation_with_system_prompt(bus: EventBus):
    agent = Agent(name="Prompted", system_prompt="You are helpful", bus=bus)
    msgs = agent.messages
    assert len(msgs) == 1
    assert msgs[0].role == "system"
    assert msgs[0].content == "You are helpful"


# ---------------------------------------------------------------------------
# Agent status transitions via pause / resume / stop
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_agent_pause(bus: EventBus):
    agent = Agent(name="P", bus=bus)
    await agent.pause()
    assert agent.status == AgentState.WAITING


@pytest.mark.asyncio
async def test_agent_resume(bus: EventBus):
    agent = Agent(name="R", bus=bus)
    await agent.pause()
    assert agent.status == AgentState.WAITING
    await agent.resume()
    assert agent.status == AgentState.IDLE


@pytest.mark.asyncio
async def test_agent_stop(bus: EventBus):
    agent = Agent(name="S", bus=bus)
    await agent.stop()
    assert agent.status == AgentState.STOPPED


@pytest.mark.asyncio
async def test_agent_is_active(bus: EventBus):
    agent = Agent(name="A", bus=bus)
    assert agent.is_active is True
    await agent.stop()
    assert agent.is_active is False


# ---------------------------------------------------------------------------
# AgentManager
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_manager_create(bus: EventBus):
    mgr = AgentManager(bus=bus)
    agent = await mgr.create_agent(name="MgrTest")
    assert isinstance(agent.id, UUID)
    assert agent.name == "MgrTest"
    assert agent.status == AgentState.IDLE


@pytest.mark.asyncio
async def test_manager_get(bus: EventBus):
    mgr = AgentManager(bus=bus)
    agent = await mgr.create_agent(name="FindMe")
    found = mgr.get_agent(agent.id)
    assert found is agent


@pytest.mark.asyncio
async def test_manager_get_missing(bus: EventBus):
    mgr = AgentManager(bus=bus)
    assert mgr.get_agent(uuid4()) is None


@pytest.mark.asyncio
async def test_manager_list(bus: EventBus):
    mgr = AgentManager(bus=bus)
    a1 = await mgr.create_agent(name="A1")
    a2 = await mgr.create_agent(name="A2")
    listed = mgr.list_agents()
    assert len(listed) == 2
    ids = {a.id for a in listed}
    assert a1.id in ids
    assert a2.id in ids


@pytest.mark.asyncio
async def test_manager_destroy(bus: EventBus):
    mgr = AgentManager(bus=bus)
    agent = await mgr.create_agent(name="Bye")
    result = await mgr.destroy_agent(agent.id)
    assert result is True
    assert mgr.get_agent(agent.id) is None


@pytest.mark.asyncio
async def test_manager_destroy_missing(bus: EventBus):
    mgr = AgentManager(bus=bus)
    result = await mgr.destroy_agent(uuid4())
    assert result is False
