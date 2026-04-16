from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.crud import get_agent_token_total, get_global_token_total
from app.db.database import get_db
from app.db.models import TokenStat

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
async def api_get_global_stats(db: AsyncSession = Depends(get_db)):
    """Get global token statistics."""
    token_total = await get_global_token_total(session=db)
    return token_total


@router.get("/agents/{agent_id}")
async def api_get_agent_stats(agent_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get token statistics for a specific agent."""
    return await get_agent_token_total(session=db, agent_id=agent_id)


@router.get("/tokens")
async def get_token_stats(db: AsyncSession = Depends(get_db)):
    """获取全局 token 使用统计"""
    result = await db.execute(
        select(
            func.coalesce(func.sum(TokenStat.total_tokens), 0),
            func.coalesce(func.sum(TokenStat.estimated_cost_usd), 0),
        )
    )
    total_tokens, total_cost = result.one()

    # 按模型分组
    model_result = await db.execute(
        select(
            TokenStat.model_type,
            func.sum(TokenStat.total_tokens),
            func.sum(TokenStat.estimated_cost_usd),
        ).group_by(TokenStat.model_type)
    )
    by_model = {}
    for row in model_result:
        by_model[row[0]] = {
            "tokens": row[1],
            "cost": row[2],
        }

    return {
        "total_tokens": total_tokens,
        "total_cost": float(total_cost),
        "by_model": by_model,
    }
