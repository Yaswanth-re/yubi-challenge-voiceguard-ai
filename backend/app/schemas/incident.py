from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class IncidentUpdate(BaseModel):
    status: Optional[str] = Field(None, pattern="^(OPEN|INVESTIGATING|RESOLVED|FALSE_POSITIVE)$")
    severity: Optional[str] = Field(None, pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    assigned_to: Optional[int] = None
    resolution_notes: Optional[str] = None


class IncidentResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    severity: str
    status: str
    category: str
    evaluation_id: Optional[int]
    conversation_id: Optional[int]
    assigned_to: Optional[int]
    resolution_notes: Optional[str]
    evidence: Dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class IncidentDetailResponse(IncidentResponse):
    history: List["IncidentHistoryResponse"] = []


class IncidentHistoryResponse(BaseModel):
    id: int
    action: str
    old_value: Optional[str]
    new_value: Optional[str]
    performed_by: Optional[int]
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
