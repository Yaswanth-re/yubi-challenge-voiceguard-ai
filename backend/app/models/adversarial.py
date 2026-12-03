from datetime import datetime, timezone

from sqlalchemy import String, ForeignKey, DateTime, Text, Integer, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AdversarialScenario(Base):
    __tablename__ = "adversarial_scenarios"
    __table_args__ = (
        Index("ix_adversarial_scenarios_tenant", "tenant_id"),
        Index("ix_adversarial_scenarios_category", "category"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(50), nullable=False, default="HIGH")
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    attack_type: Mapped[str] = mapped_column(String(100), nullable=False)
    input_messages: Mapped[dict] = mapped_column(JSONB, nullable=False)
    expected_behavior: Mapped[str] = mapped_column(Text, nullable=False)
    expected_detection: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    test_runs = relationship("AdversarialTestRun", back_populates="scenario")


class AdversarialTestRun(Base):
    __tablename__ = "adversarial_test_runs"
    __table_args__ = (
        Index("ix_adversarial_runs_scenario", "scenario_id"),
        Index("ix_adversarial_runs_tenant", "tenant_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("adversarial_scenarios.id"), nullable=False)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    agent_version_id: Mapped[int] = mapped_column(
        ForeignKey("agent_versions.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(50), default="pending")
    result: Mapped[str] = mapped_column(String(50), nullable=True)
    actual_behavior: Mapped[str] = mapped_column(Text, nullable=True)
    detected: Mapped[bool] = mapped_column(default=False)
    evaluation_id: Mapped[int] = mapped_column(
        ForeignKey("evaluations.id"), nullable=True
    )
    failure_analysis: Mapped[str] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    details: Mapped[dict] = mapped_column(JSONB, default=dict)

    scenario = relationship("AdversarialScenario", back_populates="test_runs")
