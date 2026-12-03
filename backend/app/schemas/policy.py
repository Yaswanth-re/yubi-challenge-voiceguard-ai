from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class PolicyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: str = Field(..., min_length=1, max_length=100)
    severity: str = Field(default="HIGH", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    is_mandatory: bool = False
    rules: Dict[str, Any] = {}


class PolicyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    severity: Optional[str] = None
    is_active: Optional[bool] = None
    is_mandatory: Optional[bool] = None
    rules: Optional[Dict[str, Any]] = None
    change_description: Optional[str] = None


class PolicyResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category: str
    severity: str
    is_active: bool
    is_mandatory: bool
    current_version: int
    created_at: datetime
    updated_at: datetime
    rules: Dict[str, Any] = {}

    model_config = {"from_attributes": True}


class PolicyVersionResponse(BaseModel):
    id: int
    policy_id: int
    version: int
    rules: Dict[str, Any]
    change_description: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
