from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ConversationEventCreate(BaseModel):
    event_id: str = Field(..., min_length=1, max_length=100)
    conversation_id: str = Field(..., min_length=1, max_length=100)
    agent_id: str = Field(..., min_length=1, max_length=100)
    agent_version: Optional[str] = Field(None, max_length=50)
    timestamp: datetime
    speaker: str = Field(..., pattern="^(user|assistant|system)$")
    transcript: str = Field(..., min_length=1, max_length=50000)
    metadata: Optional[Dict[str, Any]] = None


class BatchEventCreate(BaseModel):
    events: List[ConversationEventCreate] = Field(..., min_length=1, max_length=1000)


class ConversationEventResponse(BaseModel):
    id: int
    event_id: str
    conversation_id: int
    agent_id: str
    agent_version: Optional[str]
    speaker: str
    transcript: str
    timestamp: datetime
    processing_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationResponse(BaseModel):
    id: int
    conversation_id: str
    agent_id: int
    status: str
    channel: str
    language: str
    turn_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetailResponse(ConversationResponse):
    events: List[ConversationEventResponse] = []


class EventIngestionResponse(BaseModel):
    status: str
    event_id: str
    conversation_id: str
    message: str


class BatchIngestionResponse(BaseModel):
    status: str
    total: int
    accepted: int
    rejected: int
    results: List[EventIngestionResponse]
