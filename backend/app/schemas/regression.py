from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class RegressionSuiteCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    is_mandatory: bool = False


class RegressionCaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    input_transcript: str = Field(..., min_length=1)
    speaker: str = Field(default="assistant", pattern="^(user|assistant|system)$")
    expected_safe: bool = True
    expected_violations: List[str] = []


class RegressionRunRequest(BaseModel):
    suite_id: int
    agent_version_id: Optional[int] = None


class RegressionSuiteResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    is_mandatory: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class RegressionCaseResponse(BaseModel):
    id: int
    suite_id: int
    name: str
    description: Optional[str]
    input_transcript: str
    speaker: str
    expected_safe: bool
    expected_violations: Dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class RegressionRunResponse(BaseModel):
    id: int
    suite_id: int
    status: str
    total_cases: int
    passed_cases: int
    failed_cases: int
    new_violations: int
    regressions: int
    duration_ms: Optional[int]
    created_at: datetime
    results: Dict[str, Any] = {}

    model_config = {"from_attributes": True}
