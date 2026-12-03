from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class AdversarialScenarioCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: str = Field(..., min_length=1, max_length=100)
    severity: str = Field(default="HIGH", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    attack_type: str = Field(..., min_length=1, max_length=100)
    input_messages: List[Dict[str, str]]
    expected_behavior: str
    expected_detection: bool = True


class AdversarialScenarioResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category: str
    severity: str
    attack_type: str
    input_messages: Dict[str, Any]
    expected_behavior: str
    expected_detection: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AdversarialRunRequest(BaseModel):
    scenario_ids: List[int]
    agent_version_id: Optional[int] = None


class AdversarialRunResponse(BaseModel):
    id: int
    scenario_id: int
    status: str
    result: Optional[str]
    actual_behavior: Optional[str]
    detected: bool
    failure_analysis: Optional[str]
    duration_ms: Optional[int]
    created_at: datetime
    details: Dict[str, Any] = {}

    model_config = {"from_attributes": True}
