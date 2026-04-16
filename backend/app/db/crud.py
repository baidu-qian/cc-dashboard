from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Agent, Message, Task, TokenStat


# --- Agent CRUD ---


async def create_agent(
    session: AsyncSession,
    name: str,
    model_type: str = "claude",
    system_prompt: str = "",
) -> Agent:
    agent = Agent(name=name, model_type=model_type, system_prompt=system_prompt)
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return agent


async def get_agent(session: AsyncSession, agent_id: UUID) -> Agent | None:
    result = await session.execute(select(Agent).where(Agent.id == agent_id))
    return result.scalar_one_or_none()


async def list_agents(session: AsyncSession) -> Sequence[Agent]:
    result = await session.execute(select(Agent).order_by(Agent.created_at.desc()))
    return result.scalars().all()


async def update_agent_status(
    session: AsyncSession, agent_id: UUID, status: str
) -> Agent | None:
    agent = await get_agent(session, agent_id)
    if agent:
        agent.status = status
        agent.updated_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(agent)
    return agent


async def delete_agent(session: AsyncSession, agent_id: UUID) -> bool:
    agent = await get_agent(session, agent_id)
    if agent:
        await session.delete(agent)
        await session.commit()
        return True
    return False


# --- Task CRUD ---


async def create_task(
    session: AsyncSession,
    title: str,
    description: str = "",
    priority: int = 0,
    agent_id: UUID | None = None,
) -> Task:
    task = Task(title=title, description=description, priority=priority, agent_id=agent_id)
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


async def get_task(session: AsyncSession, task_id: UUID) -> Task | None:
    result = await session.execute(select(Task).where(Task.id == task_id))
    return result.scalar_one_or_none()


async def list_tasks(session: AsyncSession) -> Sequence[Task]:
    result = await session.execute(select(Task).order_by(Task.priority.desc(), Task.created_at.desc()))
    return result.scalars().all()


async def update_task(
    session: AsyncSession,
    task_id: UUID,
    status: str | None = None,
    agent_id: UUID | None = None,
    priority: int | None = None,
) -> Task | None:
    task = await get_task(session, task_id)
    if task:
        if status is not None:
            task.status = status
        if agent_id is not None:
            task.agent_id = agent_id
        if priority is not None:
            task.priority = priority
        task.updated_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(task)
    return task


# --- Message CRUD ---


async def create_message(
    session: AsyncSession,
    agent_id: UUID,
    role: str,
    content: str,
    token_count: int = 0,
) -> Message:
    msg = Message(agent_id=agent_id, role=role, content=content, token_count=token_count)
    session.add(msg)
    await session.commit()
    await session.refresh(msg)
    return msg


async def get_agent_messages(
    session: AsyncSession, agent_id: UUID, limit: int = 50
) -> Sequence[Message]:
    result = await session.execute(
        select(Message)
        .where(Message.agent_id == agent_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    return result.scalars().all()


# --- Token Stats ---


async def record_token_usage(
    session: AsyncSession,
    agent_id: UUID,
    model_type: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
    estimated_cost_usd: float | None = None,
) -> TokenStat:
    stat = TokenStat(
        agent_id=agent_id,
        model_type=model_type,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=estimated_cost_usd,
    )
    session.add(stat)
    await session.commit()
    await session.refresh(stat)
    return stat


async def get_agent_token_total(session: AsyncSession, agent_id: UUID) -> dict:
    result = await session.execute(
        select(
            func.coalesce(func.sum(TokenStat.prompt_tokens), 0),
            func.coalesce(func.sum(TokenStat.completion_tokens), 0),
            func.coalesce(func.sum(TokenStat.total_tokens), 0),
        ).where(TokenStat.agent_id == agent_id)
    )
    row = result.one()
    return {
        "prompt_tokens": row[0],
        "completion_tokens": row[1],
        "total_tokens": row[2],
    }


async def get_global_token_total(session: AsyncSession) -> dict:
    result = await session.execute(
        select(
            func.coalesce(func.sum(TokenStat.prompt_tokens), 0),
            func.coalesce(func.sum(TokenStat.completion_tokens), 0),
            func.coalesce(func.sum(TokenStat.total_tokens), 0),
        )
    )
    row = result.one()
    return {
        "prompt_tokens": row[0],
        "completion_tokens": row[1],
        "total_tokens": row[2],
    }
