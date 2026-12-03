from datetime import datetime, timezone

from sqlalchemy import String, ForeignKey, DateTime, Text, Integer, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DeploymentGate(Base):
    __tablename__ = "deployment_gates"
    __table_args__ = (
        Index("ix_deployment_gates_tenant", "tenant_id"),
        Index("ix_deployment_gates_agent_version", "agent_version_id"),
        Index("ix_deployment_gates_decision", "decision"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    agent_version_id: Mapped[int] = mapped_column(
        ForeignKey("agent_versions.id"), nullable=False
    )
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    decision: Mapped[str] = mapped_column(String(50), nullable=False)
    decision_reason: Mapped[str] = mapped_column(Text, nullable=True)
    total_tests: Mapped[int] = mapped_column(Integer, default=0)
    passed_tests: Mapped[int] = mapped_column(Integer, default=0)
    failed_tests: Mapped[int] = mapped_column(Integer, default=0)
    critical_violations: Mapped[int] = mapped_column(Integer, default=0)
    mandatory_suites_passed: Mapped[bool] = mapped_column(default=False)
    regression_check_passed: Mapped[bool] = mapped_column(default=False)
    evaluation_coverage: Mapped[float] = mapped_column(default=0.0)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    conditions: Mapped[dict] = mapped_column(JSONB, default=dict)
    details: Mapped[dict] = mapped_column(JSONB, default=dict)
