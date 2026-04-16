"""Tests for REST API endpoints using httpx AsyncClient with mocked dependencies."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
async def client():
    """Async test client that routes requests to the FastAPI app in-memory."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def _make_agent_response(agent_id=None):
    """Build a mock DB-row-like object matching AgentResponse fields."""
    now = datetime.now(timezone.utc)
    row = MagicMock()
    row.id = agent_id or uuid4()
    row.name = "TestAgent"
    row.model_type = "claude"
    row.status = "idle"
    row.system_prompt = ""
    row.parent_agent_id = None
    row.created_at = now
    row.updated_at = now
    return row


# ---------------------------------------------------------------------------
# GET /api/health
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# POST /api/agents  (create)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_agent(client: AsyncClient):
    mock_row = _make_agent_response()

    async def _fake_db_create(session, **kw):
        return mock_row

    mock_agent_instance = MagicMock()
    mock_agent_instance.id = mock_row.id

    with (
        patch("app.api.agents.db_create_agent", side_effect=_fake_db_create),
        patch("app.api.agents.agent_manager") as mock_mgr,
    ):
        mock_mgr.create_agent = AsyncMock(return_value=mock_agent_instance)

        resp = await client.post(
            "/api/agents",
            json={"name": "TestAgent", "model_type": "claude"},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "TestAgent"
        assert body["model_type"] == "claude"


# ---------------------------------------------------------------------------
# GET /api/agents  (list)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_agents(client: AsyncClient):
    mock_rows = [_make_agent_response(), _make_agent_response()]

    async def _fake_db_list(session):
        return mock_rows

    with patch("app.api.agents.db_list_agents", side_effect=_fake_db_list):
        resp = await client.get("/api/agents")
        assert resp.status_code == 200
        body = resp.json()
        assert len(body) == 2


# ---------------------------------------------------------------------------
# GET /api/agents/{id}  (detail)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_agent(client: AsyncClient):
    mock_row = _make_agent_response()

    async def _fake_db_get(session, agent_id):
        return mock_row

    with patch("app.api.agents.db_get_agent", side_effect=_fake_db_get):
        resp = await client.get(f"/api/agents/{mock_row.id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "TestAgent"


@pytest.mark.asyncio
async def test_get_agent_not_found(client: AsyncClient):
    uid = uuid4()

    async def _fake_db_get(session, agent_id):
        return None

    with patch("app.api.agents.db_get_agent", side_effect=_fake_db_get):
        resp = await client.get(f"/api/agents/{uid}")
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# DELETE /api/agents/{id}
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_agent(client: AsyncClient):
    uid = uuid4()

    async def _fake_db_delete(session, agent_id):
        return True

    with (
        patch("app.api.agents.db_delete_agent", side_effect=_fake_db_delete),
        patch("app.api.agents.agent_manager") as mock_mgr,
    ):
        mock_mgr.destroy_agent = AsyncMock(return_value=True)

        resp = await client.delete(f"/api/agents/{uid}")
        assert resp.status_code == 204


# ---------------------------------------------------------------------------
# POST /api/agents/{id}/pause
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_pause_agent(client: AsyncClient):
    uid = uuid4()
    mock_agent = MagicMock()
    mock_agent.pause = AsyncMock()

    with patch("app.api.agents.agent_manager") as mock_mgr:
        mock_mgr.get_agent.return_value = mock_agent

        resp = await client.post(f"/api/agents/{uid}/pause")
        assert resp.status_code == 200
        assert resp.json()["status"] == "paused"
        mock_agent.pause.assert_awaited_once()


@pytest.mark.asyncio
async def test_pause_agent_not_found(client: AsyncClient):
    uid = uuid4()

    with patch("app.api.agents.agent_manager") as mock_mgr:
        mock_mgr.get_agent.return_value = None

        resp = await client.post(f"/api/agents/{uid}/pause")
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# POST /api/agents/{id}/resume
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_resume_agent(client: AsyncClient):
    uid = uuid4()
    mock_agent = MagicMock()
    mock_agent.resume = AsyncMock()

    with patch("app.api.agents.agent_manager") as mock_mgr:
        mock_mgr.get_agent.return_value = mock_agent

        resp = await client.post(f"/api/agents/{uid}/resume")
        assert resp.status_code == 200
        assert resp.json()["status"] == "resumed"
        mock_agent.resume.assert_awaited_once()


# ---------------------------------------------------------------------------
# POST /api/agents/{id}/stop
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_stop_agent(client: AsyncClient):
    uid = uuid4()
    mock_agent = MagicMock()
    mock_agent.stop = AsyncMock()

    async def _fake_db_update(session, agent_id, status):
        return True

    with (
        patch("app.api.agents.agent_manager") as mock_mgr,
        patch("app.api.agents.db_update_agent_status", side_effect=_fake_db_update),
    ):
        mock_mgr.get_agent.return_value = mock_agent

        resp = await client.post(f"/api/agents/{uid}/stop")
        assert resp.status_code == 200
        assert resp.json()["status"] == "stopped"
        mock_agent.stop.assert_awaited_once()
