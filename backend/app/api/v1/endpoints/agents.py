from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.agent import Agent, AgentVersion
from app.schemas.agent import AgentCreate, AgentResponse, AgentVersionCreate, AgentVersionResponse, AgentDetailResponse
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/agents", tags=["Agents"])


@router.get("", response_model=PaginatedResponse[AgentResponse])
async def list_agents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    total_result = await db.execute(
        select(func.count(Agent.id)).where(Agent.tenant_id == current_user.tenant_id)
    )
    total = total_result.scalar()

    result = await db.execute(
        select(Agent)
        .where(Agent.tenant_id == current_user.tenant_id)
        .order_by(Agent.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    agents = result.scalars().all()
    return PaginatedResponse.create(agents, total, page, page_size)


@router.post("", response_model=AgentResponse, status_code=201)
async def create_agent(
    data: AgentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = await db.execute(
        select(Agent).where(Agent.agent_id == data.agent_id, Agent.tenant_id == current_user.tenant_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Agent ID already exists")

    agent = Agent(
        agent_id=data.agent_id,
        name=data.name,
        description=data.description,
        tenant_id=current_user.tenant_id,
        metadata_=data.metadata or {},
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return agent


@router.get("/{agent_id}", response_model=AgentDetailResponse)
async def get_agent(
    agent_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id, Agent.tenant_id == current_user.tenant_id)
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.post("/{agent_id}/versions", response_model=AgentVersionResponse, status_code=201)
async def create_agent_version(
    agent_id: int,
    data: AgentVersionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id, Agent.tenant_id == current_user.tenant_id)
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    existing = await db.execute(
        select(AgentVersion).where(
            AgentVersion.agent_id == agent_id, AgentVersion.version == data.version
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Version already exists")

    version = AgentVersion(
        agent_id=agent_id,
        version=data.version,
        release_notes=data.release_notes,
        config=data.config or {},
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)
    return version
