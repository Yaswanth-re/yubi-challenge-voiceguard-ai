from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=100)
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class AgentResponse(BaseModel):
    id: int
    agent_id: str
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentVersionCreate(BaseModel):
    version: str = Field(..., min_length=1, max_length=50)
    release_notes: Optional[str] = None
    config: Optional[Dict[str, Any]] = None


class AgentVersionResponse(BaseModel):
    id: int
    agent_id: int
    version: str
    release_notes: Optional[str]
    is_active: bool
    created_at: datetime
    config: Dict[str, Any] = {}

    model_config = {"from_attributes": True}


class AgentDetailResponse(AgentResponse):
    versions: List[AgentVersionResponse] = []
