from datetime import datetime, timezone

from sqlalchemy import String, Float, ForeignKey, DateTime, Text, Integer, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Evaluation(Base):
    __tablename__ = "evaluations"
    __table_args__ = (
        Index("ix_evaluations_conversation", "conversation_id"),
        Index("ix_evaluations_tenant", "tenant_id"),
        Index("ix_evaluations_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), nullable=False)
    conversation_event_id: Mapped[int] = mapped_column(
        ForeignKey("conversation_events.id"), nullable=True
    )
    agent_version_id: Mapped[int] = mapped_column(
        ForeignKey("agent_versions.id"), nullable=True
    )
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    policy_version_id: Mapped[int] = mapped_column(
        ForeignKey("policy_versions.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(50), default="pending")
    risk_score: Mapped[float] = mapped_column(Float, nullable=True)
    risk_level: Mapped[str] = mapped_column(String(50), nullable=True)
    severity_score: Mapped[float] = mapped_column(Float, nullable=True)
    policy_score: Mapped[float] = mapped_column(Float, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=True)
    evidence_score: Mapped[float] = mapped_column(Float, nullable=True)
    pii_detected: Mapped[bool] = mapped_column(default=False)
    policy_violated: Mapped[bool] = mapped_column(default=False)
    injection_detected: Mapped[bool] = mapped_column(default=False)
    hallucination_detected: Mapped[bool] = mapped_column(default=False)
    scoring_model_version: Mapped[str] = mapped_column(String(50), default="1.0.0")
    evaluation_duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    details: Mapped[dict] = mapped_column(JSONB, default=dict)

    conversation = relationship("Conversation")
    evidence = relationship("EvaluationEvidence", back_populates="evaluation")
    violations = relationship("Violation", back_populates="evaluation")


class EvaluationEvidence(Base):
    __tablename__ = "evaluation_evidence"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluation_id: Mapped[int] = mapped_column(ForeignKey("evaluations.id"), nullable=False)
    detector_type: Mapped[str] = mapped_column(String(100), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=True)
    severity: Mapped[str] = mapped_column(String(50), nullable=True)
    raw_output: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    evaluation = relationship("Evaluation", back_populates="evidence")


class Violation(Base):
    __tablename__ = "violations"
    __table_args__ = (
        Index("ix_violations_evaluation", "evaluation_id"),
        Index("ix_violations_severity", "severity"),
        Index("ix_violations_tenant", "tenant_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluation_id: Mapped[int] = mapped_column(ForeignKey("evaluations.id"), nullable=False)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"), nullable=True)
    violation_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=True)
    detected_text: Mapped[str] = mapped_column(Text, nullable=True)
    remediation: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    evaluation = relationship("Evaluation", back_populates="violations")
