"""Initial schema

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # tenants
    op.create_table("tenants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("slug", sa.String(100), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # users
    op.create_table("users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("role", sa.String(50), nullable=False, default="VIEWER"),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email_tenant", "users", ["email", "tenant_id"], unique=True)

    # agents
    op.create_table("agents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("agent_id", sa.String(100), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), default={}),
    )

    # agent_versions
    op.create_table("agent_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("agent_id", sa.Integer(), sa.ForeignKey("agents.id"), nullable=False),
        sa.Column("version", sa.String(50), nullable=False),
        sa.Column("release_notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("config", postgresql.JSONB(), default={}),
    )
    op.create_index("ix_agent_versions_agent_version", "agent_versions", ["agent_id", "version"], unique=True)

    # policies
    op.create_table("policies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(50), nullable=False),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("is_mandatory", sa.Boolean(), default=False),
        sa.Column("current_version", sa.Integer(), default=1),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rules", postgresql.JSONB(), default={}),
    )

    # policy_versions
    op.create_table("policy_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("policy_id", sa.Integer(), sa.ForeignKey("policies.id"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("rules", postgresql.JSONB(), nullable=False),
        sa.Column("change_description", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_policy_versions_policy_version", "policy_versions", ["policy_id", "version"], unique=True)

    # conversations
    op.create_table("conversations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("conversation_id", sa.String(100), nullable=False, unique=True),
        sa.Column("agent_id", sa.Integer(), sa.ForeignKey("agents.id"), nullable=False),
        sa.Column("agent_version_id", sa.Integer(), sa.ForeignKey("agent_versions.id"), nullable=True),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("status", sa.String(50), default="active"),
        sa.Column("channel", sa.String(50), default="voice"),
        sa.Column("language", sa.String(10), default="en"),
        sa.Column("turn_count", sa.Integer(), default=0),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), default={}),
    )
    op.create_index("ix_conversations_tenant_agent", "conversations", ["tenant_id", "agent_id"])

    # conversation_events
    op.create_table("conversation_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.String(100), nullable=False, unique=True),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id"), nullable=False),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("agent_id", sa.String(100), nullable=False),
        sa.Column("agent_version", sa.String(50), nullable=True),
        sa.Column("speaker", sa.String(50), nullable=False),
        sa.Column("transcript", sa.Text(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=True),
        sa.Column("processing_status", sa.String(50), default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), default={}),
    )
    op.create_index("ix_conv_events_conversation", "conversation_events", ["conversation_id"])
    op.create_index("ix_conv_events_tenant", "conversation_events", ["tenant_id"])

    # evaluations
    op.create_table("evaluations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id"), nullable=False),
        sa.Column("conversation_event_id", sa.Integer(), sa.ForeignKey("conversation_events.id"), nullable=True),
        sa.Column("agent_version_id", sa.Integer(), sa.ForeignKey("agent_versions.id"), nullable=True),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("policy_version_id", sa.Integer(), sa.ForeignKey("policy_versions.id"), nullable=True),
        sa.Column("status", sa.String(50), default="pending"),
        sa.Column("risk_score", sa.Float(), nullable=True),
        sa.Column("risk_level", sa.String(50), nullable=True),
        sa.Column("severity_score", sa.Float(), nullable=True),
        sa.Column("policy_score", sa.Float(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("evidence_score", sa.Float(), nullable=True),
        sa.Column("pii_detected", sa.Boolean(), default=False),
        sa.Column("policy_violated", sa.Boolean(), default=False),
        sa.Column("injection_detected", sa.Boolean(), default=False),
        sa.Column("hallucination_detected", sa.Boolean(), default=False),
        sa.Column("scoring_model_version", sa.String(50), default="1.0.0"),
        sa.Column("evaluation_duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", postgresql.JSONB(), default={}),
    )
    op.create_index("ix_evaluations_conversation", "evaluations", ["conversation_id"])
    op.create_index("ix_evaluations_tenant", "evaluations", ["tenant_id"])

    # evaluation_evidence
    op.create_table("evaluation_evidence",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("evaluation_id", sa.Integer(), sa.ForeignKey("evaluations.id"), nullable=False),
        sa.Column("detector_type", sa.String(100), nullable=False),
        sa.Column("evidence_type", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("severity", sa.String(50), nullable=True),
        sa.Column("raw_output", postgresql.JSONB(), default={}),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # violations
    op.create_table("violations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("evaluation_id", sa.Integer(), sa.ForeignKey("evaluations.id"), nullable=False),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("policy_id", sa.Integer(), sa.ForeignKey("policies.id"), nullable=True),
        sa.Column("violation_type", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("detected_text", sa.Text(), nullable=True),
        sa.Column("remediation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_violations_evaluation", "violations", ["evaluation_id"])
    op.create_index("ix_violations_severity", "violations", ["severity"])
    op.create_index("ix_violations_tenant", "violations", ["tenant_id"])

    # incidents
    op.create_table("incidents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("evaluation_id", sa.Integer(), sa.ForeignKey("evaluations.id"), nullable=True),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id"), nullable=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("severity", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), default="OPEN"),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("assigned_to", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("evidence", postgresql.JSONB(), default={}),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_incidents_tenant", "incidents", ["tenant_id"])
    op.create_index("ix_incidents_severity", "incidents", ["severity"])
    op.create_index("ix_incidents_status", "incidents", ["status"])

    # incident_history
    op.create_table("incident_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id"), nullable=False),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("old_value", sa.Text(), nullable=True),
        sa.Column("new_value", sa.Text(), nullable=True),
        sa.Column("performed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # adversarial_scenarios
    op.create_table("adversarial_scenarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(50), nullable=False),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("attack_type", sa.String(100), nullable=False),
        sa.Column("input_messages", postgresql.JSONB(), nullable=False),
        sa.Column("expected_behavior", sa.Text(), nullable=False),
        sa.Column("expected_detection", sa.Boolean(), default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # adversarial_test_runs
    op.create_table("adversarial_test_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("scenario_id", sa.Integer(), sa.ForeignKey("adversarial_scenarios.id"), nullable=False),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("agent_version_id", sa.Integer(), sa.ForeignKey("agent_versions.id"), nullable=True),
        sa.Column("status", sa.String(50), default="pending"),
        sa.Column("result", sa.String(50), nullable=True),
        sa.Column("actual_behavior", sa.Text(), nullable=True),
        sa.Column("detected", sa.Boolean(), default=False),
        sa.Column("evaluation_id", sa.Integer(), sa.ForeignKey("evaluations.id"), nullable=True),
        sa.Column("failure_analysis", sa.Text(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", postgresql.JSONB(), default={}),
    )

    # regression_suites
    op.create_table("regression_suites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("is_mandatory", sa.Boolean(), default=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # regression_cases
    op.create_table("regression_cases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("suite_id", sa.Integer(), sa.ForeignKey("regression_suites.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("input_transcript", sa.Text(), nullable=False),
        sa.Column("speaker", sa.String(50), default="assistant"),
        sa.Column("expected_safe", sa.Boolean(), nullable=False),
        sa.Column("expected_violations", postgresql.JSONB(), default={}),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # regression_runs
    op.create_table("regression_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("suite_id", sa.Integer(), sa.ForeignKey("regression_suites.id"), nullable=False),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("agent_version_id", sa.Integer(), sa.ForeignKey("agent_versions.id"), nullable=True),
        sa.Column("status", sa.String(50), default="pending"),
        sa.Column("total_cases", sa.Integer(), default=0),
        sa.Column("passed_cases", sa.Integer(), default=0),
        sa.Column("failed_cases", sa.Integer(), default=0),
        sa.Column("new_violations", sa.Integer(), default=0),
        sa.Column("regressions", sa.Integer(), default=0),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("results", postgresql.JSONB(), default={}),
    )

    # deployment_gates
    op.create_table("deployment_gates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("agent_version_id", sa.Integer(), sa.ForeignKey("agent_versions.id"), nullable=False),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("decision", sa.String(50), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("total_tests", sa.Integer(), default=0),
        sa.Column("passed_tests", sa.Integer(), default=0),
        sa.Column("failed_tests", sa.Integer(), default=0),
        sa.Column("critical_violations", sa.Integer(), default=0),
        sa.Column("mandatory_suites_passed", sa.Boolean(), default=False),
        sa.Column("regression_check_passed", sa.Boolean(), default=False),
        sa.Column("evaluation_coverage", sa.Float(), default=0.0),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("conditions", postgresql.JSONB(), default={}),
        sa.Column("details", postgresql.JSONB(), default={}),
    )

    # audit_logs
    op.create_table("audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("entity_type", sa.String(100), nullable=False),
        sa.Column("entity_id", sa.String(100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("old_values", postgresql.JSONB(), nullable=True),
        sa.Column("new_values", postgresql.JSONB(), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_logs_tenant", "audit_logs", ["tenant_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"])
    op.create_index("ix_audit_logs_created", "audit_logs", ["created_at"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("deployment_gates")
    op.drop_table("regression_runs")
    op.drop_table("regression_cases")
    op.drop_table("regression_suites")
    op.drop_table("adversarial_test_runs")
    op.drop_table("adversarial_scenarios")
    op.drop_table("incident_history")
    op.drop_table("incidents")
    op.drop_table("violations")
    op.drop_table("evaluation_evidence")
    op.drop_table("evaluations")
    op.drop_table("conversation_events")
    op.drop_table("conversations")
    op.drop_table("policy_versions")
    op.drop_table("policies")
    op.drop_table("agent_versions")
    op.drop_table("agents")
    op.drop_table("users")
    op.drop_table("tenants")
