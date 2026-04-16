import pytest
from uuid import uuid4

from app.core.event_bus import EventBus, Event, EventType


@pytest.mark.asyncio
async def test_subscribe_and_publish():
    bus = EventBus()
    received = []

    async def handler(event: Event):
        received.append(event)

    bus.subscribe(EventType.AGENT_STATUS_CHANGED, handler)
    await bus.publish(Event(type=EventType.AGENT_STATUS_CHANGED, data={"status": "working"}))

    assert len(received) == 1
    assert received[0].data["status"] == "working"


@pytest.mark.asyncio
async def test_unsubscribe():
    bus = EventBus()
    received = []

    async def handler(event: Event):
        received.append(event)

    bus.subscribe(EventType.AGENT_STATUS_CHANGED, handler)
    bus.unsubscribe(EventType.AGENT_STATUS_CHANGED, handler)
    await bus.publish(Event(type=EventType.AGENT_STATUS_CHANGED, data={}))

    assert len(received) == 0


@pytest.mark.asyncio
async def test_global_handler():
    bus = EventBus()
    received = []

    async def handler(event: Event):
        received.append(event)

    bus.subscribe_all(handler)
    await bus.publish(Event(type=EventType.AGENT_CREATED, data={"name": "test"}))
    await bus.publish(Event(type=EventType.AGENT_DESTROYED, data={}))

    assert len(received) == 2


@pytest.mark.asyncio
async def test_convenience_methods():
    bus = EventBus()
    received = []

    async def handler(event: Event):
        received.append(event)

    bus.subscribe(EventType.AGENT_STATUS_CHANGED, handler)
    agent_id = uuid4()
    await bus.publish_agent_status(agent_id, "working", "Testing...")

    assert len(received) == 1
    assert received[0].agent_id == agent_id
    assert received[0].data["status"] == "working"


@pytest.mark.asyncio
async def test_multiple_handlers_same_event():
    bus = EventBus()
    results_a = []
    results_b = []

    async def handler_a(event: Event):
        results_a.append(event)

    async def handler_b(event: Event):
        results_b.append(event)

    bus.subscribe(EventType.AGENT_CREATED, handler_a)
    bus.subscribe(EventType.AGENT_CREATED, handler_b)
    await bus.publish(Event(type=EventType.AGENT_CREATED, data={"name": "multi"}))

    assert len(results_a) == 1
    assert len(results_b) == 1


@pytest.mark.asyncio
async def test_publish_no_subscribers():
    bus = EventBus()
    # Should not raise
    await bus.publish(Event(type=EventType.AGENT_MESSAGE, data={"content": "hello"}))


@pytest.mark.asyncio
async def test_global_and_specific_handler_both_fire():
    bus = EventBus()
    specific = []
    global_events = []

    async def specific_handler(event: Event):
        specific.append(event)

    async def global_handler(event: Event):
        global_events.append(event)

    bus.subscribe(EventType.TOKEN_USAGE_UPDATED, specific_handler)
    bus.subscribe_all(global_handler)
    await bus.publish(Event(type=EventType.TOKEN_USAGE_UPDATED, data={"tokens": 100}))

    assert len(specific) == 1
    assert len(global_events) == 1


@pytest.mark.asyncio
async def test_publish_agent_message():
    bus = EventBus()
    received = []

    async def handler(event: Event):
        received.append(event)

    bus.subscribe(EventType.AGENT_MESSAGE, handler)
    agent_id = uuid4()
    await bus.publish_agent_message(agent_id, "Hello from agent", is_streaming=True)

    assert len(received) == 1
    assert received[0].agent_id == agent_id
    assert received[0].data["content"] == "Hello from agent"
    assert received[0].data["is_streaming"] is True
