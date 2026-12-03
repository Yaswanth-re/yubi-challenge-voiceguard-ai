from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.agent import Agent, AgentVersion
from app.models.conversation import Conversation, ConversationEvent
from app.schemas.conversation import (
    ConversationEventCreate,
    BatchEventCreate,
    ConversationEventResponse,
    ConversationResponse,
    ConversationDetailResponse,
    EventIngestionResponse,
    BatchIngestionResponse,
)
from app.services.kafka.producer import kafka_producer
from app.utils.pagination import PaginatedResponse
from app.utils.metrics import events_received_counter

router = APIRouter(prefix="/conversations", tags=["Conversations"])


async def _ingest_single_event(
    event_data: ConversationEventCreate,
    db: AsyncSession,
    tenant_id: int,
) -> EventIngestionResponse:
    existing = await db.execute(
        select(ConversationEvent).where(ConversationEvent.event_id == event_data.event_id)
    )
    if existing.scalar_one_or_none():
        return EventIngestionResponse(
            status="duplicate",
            event_id=event_data.event_id,
            conversation_id=event_data.conversation_id,
            message="Duplicate event ID, skipped",
        )

    agent_result = await db.execute(
        select(Agent).where(
            Agent.agent_id == event_data.agent_id,
            Agent.tenant_id == tenant_id,
        )
    )
    agent = agent_result.scalar_one_or_none()
    if not agent:
        agent = Agent(
            agent_id=event_data.agent_id,
            name=f"Agent {event_data.agent_id}",
            tenant_id=tenant_id,
        )
        db.add(agent)
        await db.flush()

    agent_version = None
    if event_data.agent_version:
        av_result = await db.execute(
            select(AgentVersion).where(
                AgentVersion.agent_id == agent.id,
                AgentVersion.version == event_data.agent_version,
            )
        )
        agent_version = av_result.scalar_one_or_none()
        if not agent_version:
            agent_version = AgentVersion(
                agent_id=agent.id,
                version=event_data.agent_version,
            )
            db.add(agent_version)
            await db.flush()

    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.conversation_id == event_data.conversation_id,
            Conversation.tenant_id == tenant_id,
        )
    )
    conversation = conv_result.scalar_one_or_none()
    if not conversation:
        conversation = Conversation(
            conversation_id=event_data.conversation_id,
            agent_id=agent.id,
            agent_version_id=agent_version.id if agent_version else None,
            tenant_id=tenant_id,
            channel=event_data.metadata.get("channel", "voice") if event_data.metadata else "voice",
            language=event_data.metadata.get("language", "en") if event_data.metadata else "en",
        )
        db.add(conversation)
        await db.flush()

    event = ConversationEvent(
        event_id=event_data.event_id,
        conversation_id=conversation.id,
        tenant_id=tenant_id,
        agent_id=event_data.agent_id,
        agent_version=event_data.agent_version,
        speaker=event_data.speaker,
        transcript=event_data.transcript,
        timestamp=event_data.timestamp,
        processing_status="pending",
        metadata_=event_data.metadata or {},
    )
    db.add(event)
    conversation.turn_count += 1
    await db.flush()

    events_received_counter.labels(tenant_id=str(tenant_id)).inc()

    kafka_producer.publish(
        topic="voiceguard.conversation.events",
        key=event_data.event_id,
        value={
            "event_id": event_data.event_id,
            "conversation_id": event_data.conversation_id,
            "tenant_id": tenant_id,
            "agent_id": event_data.agent_id,
            "agent_version": event_data.agent_version,
            "speaker": event_data.speaker,
            "timestamp": event_data.timestamp.isoformat(),
        },
    )

    return EventIngestionResponse(
        status="accepted",
        event_id=event_data.event_id,
        conversation_id=event_data.conversation_id,
        message="Event accepted for processing",
    )


@router.post("/events", response_model=EventIngestionResponse, status_code=202)
async def ingest_event(
    event: ConversationEventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await _ingest_single_event(event, db, current_user.tenant_id)
    await db.commit()
    return result


@router.post("/batch", response_model=BatchIngestionResponse, status_code=202)
async def ingest_batch(
    batch: BatchEventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = []
    accepted = 0
    rejected = 0

    for event_data in batch.events:
        try:
            r = await _ingest_single_event(event_data, db, current_user.tenant_id)
            results.append(r)
            if r.status == "accepted":
                accepted += 1
            else:
                rejected += 1
        except Exception as e:
            rejected += 1
            results.append(EventIngestionResponse(
                status="error",
                event_id=event_data.event_id,
                conversation_id=event_data.conversation_id,
                message=str(e),
            ))

    await db.commit()
    return BatchIngestionResponse(
        status="processed",
        total=len(batch.events),
        accepted=accepted,
        rejected=rejected,
        results=results,
    )


@router.get("", response_model=PaginatedResponse[ConversationResponse])
async def list_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    agent_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    filters = [Conversation.tenant_id == current_user.tenant_id]
    if agent_id:
        agent_result = await db.execute(
            select(Agent).where(Agent.agent_id == agent_id, Agent.tenant_id == current_user.tenant_id)
        )
        agent = agent_result.scalar_one_or_none()
        if agent:
            filters.append(Conversation.agent_id == agent.id)

    offset = (page - 1) * page_size
    total_result = await db.execute(select(func.count(Conversation.id)).where(*filters))
    total = total_result.scalar()

    result = await db.execute(
        select(Conversation).where(*filters)
        .order_by(Conversation.updated_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    conversations = result.scalars().all()
    return PaginatedResponse.create(conversations, total, page, page_size)


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Conversation).where(
            Conversation.conversation_id == conversation_id,
            Conversation.tenant_id == current_user.tenant_id,
        )
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    events_result = await db.execute(
        select(ConversationEvent)
        .where(ConversationEvent.conversation_id == conv.id)
        .order_by(ConversationEvent.timestamp)
    )
    conv.events = events_result.scalars().all()
    return conv
