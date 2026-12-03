from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class DeploymentGateRequest(BaseModel):
    agent_version_id: int
    suite_ids: Optional[List[int]] = None
    require_zero_critical: bool = True
    minimum_test_coverage: float = Field(default=80.0, ge=0, le=100)


class DeploymentGateResponse(BaseModel):
    id: int
    agent_version_id: int
    decision: str
    decision_reason: Optional[str]
    total_tests: int
    passed_tests: int
    failed_tests: int
    critical_violations: int
    mandatory_suites_passed: bool
    regression_check_passed: bool
    evaluation_coverage: float
    created_at: datetime
    conditions: Dict[str, Any] = {}
    details: Dict[str, Any] = {}

    model_config = {"from_attributes": True}
