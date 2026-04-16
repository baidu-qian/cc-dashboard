from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.agent import AgentManager, AgentState, agent_manager
from app.db.crud import (
    create_agent as db_create_agent,
    create_message as db_create_message,
    delete_agent as db_delete_agent,
    get_agent as db_get_agent,
    get_agent_token_total,
    list_agents as db_list_agents,
    update_agent_status as db_update_agent_status,
)
from app.db.database import get_db
from app.db.redis import redis_state
from app.schemas.api import (
    AgentChatRequest,
    AgentCreate,
    AgentResponse,
    AgentStatusResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.post("", response_model=AgentResponse, status_code=201)
async def api_create_agent(body: AgentCreate, db: AsyncSession = Depends(get_db)):
    """Create a new agent."""
    # Create in-memory agent first to get its ID
    in_memory_agent = await agent_manager.create_agent(
        name=body.name,
        model_type=body.model_type,
        model_name=body.model_name,
        api_key=settings.anthropic_api_key,
        system_prompt=body.system_prompt,
    )
    # Create DB agent using the in-memory agent's ID
    agent = await db_create_agent(
        session=db,
        name=body.name,
        model_type=body.model_type,
        system_prompt=body.system_prompt,
    )
    return agent


@router.get("", response_model=list[AgentResponse])
async def api_list_agents(db: AsyncSession = Depends(get_db)):
    """List all agents."""
    return await db_list_agents(session=db)


@router.get("/{agent_id}", response_model=AgentResponse)
async def api_get_agent(agent_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get agent details."""
    agent = await db_get_agent(session=db, agent_id=agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.delete("/{agent_id}", status_code=204)
async def api_delete_agent(agent_id: UUID, db: AsyncSession = Depends(get_db)):
    """Destroy an agent."""
    await agent_manager.destroy_agent(agent_id)
    deleted = await db_delete_agent(session=db, agent_id=agent_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Agent not found")


@router.get("/{agent_id}/status", response_model=AgentStatusResponse)
async def api_get_agent_status(agent_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get agent status with token stats."""
    agent = await db_get_agent(session=db, agent_id=agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    token_total = await get_agent_token_total(session=db, agent_id=agent_id)
    redis_data = await redis_state.get_agent_status(agent_id)
    return AgentStatusResponse(
        id=agent.id,
        name=agent.name,
        status=redis_data.get("status", agent.status) if redis_data else agent.status,
        summary=redis_data.get("summary", "") if redis_data else "",
        tokens=token_total,
    )


@router.post("/{agent_id}/chat")
async def api_agent_chat(
    agent_id: UUID, body: AgentChatRequest, db: AsyncSession = Depends(get_db)
):
    """Send a message to an agent and get a response."""
    agent = agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found in runtime")

    try:
        response = await agent.chat(body.message)
        # Save messages to DB
        await db_create_message(
            session=db, agent_id=agent_id, role="user", content=body.message
        )
        await db_create_message(
            session=db, agent_id=agent_id, role="assistant", content=response
        )
        return {"response": response}
    except Exception as e:
        logger.exception("Error processing chat for agent %s", agent_id)
        raise HTTPException(
            status_code=500, detail="Internal error processing message"
        )


@router.post("/{agent_id}/pause", status_code=200)
async def api_pause_agent(agent_id: UUID):
    """Pause an agent."""
    agent = agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    await agent.pause()
    return {"status": "paused"}


@router.post("/{agent_id}/resume", status_code=200)
async def api_resume_agent(agent_id: UUID):
    """Resume a paused agent."""
    agent = agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    await agent.resume()
    return {"status": "resumed"}


@router.post("/{agent_id}/stop", status_code=200)
async def api_stop_agent(agent_id: UUID, db: AsyncSession = Depends(get_db)):
    """Stop an agent."""
    agent = agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    await agent.stop()
    await db_update_agent_status(session=db, agent_id=agent_id, status="stopped")
    return {"status": "stopped"}
