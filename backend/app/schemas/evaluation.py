from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class EvaluationRequest(BaseModel):
    conversation_id: str
    detectors: Optional[List[str]] = None
    policy_ids: Optional[List[int]] = None


class EvaluationResponse(BaseModel):
    id: int
    conversation_id: int
    status: str
    risk_score: Optional[float]
    risk_level: Optional[str]
    severity_score: Optional[float]
    policy_score: Optional[float]
    confidence_score: Optional[float]
    evidence_score: Optional[float]
    pii_detected: bool
    policy_violated: bool
    injection_detected: bool
    hallucination_detected: bool
    scoring_model_version: str
    evaluation_duration_ms: Optional[int]
    created_at: datetime
    details: Dict[str, Any] = {}

    model_config = {"from_attributes": True}


class EvaluationDetailResponse(EvaluationResponse):
    evidence: List["EvidenceResponse"] = []
    violations: List["ViolationResponse"] = []


class EvidenceResponse(BaseModel):
    id: int
    detector_type: str
    evidence_type: str
    description: str
    confidence: Optional[float]
    severity: Optional[str]
    raw_output: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class ViolationResponse(BaseModel):
    id: int
    violation_type: str
    severity: str
    description: str
    evidence: Optional[str]
    confidence: Optional[float]
    detected_text: Optional[str]
    remediation: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
