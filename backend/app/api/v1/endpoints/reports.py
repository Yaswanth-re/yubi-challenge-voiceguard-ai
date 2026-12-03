from datetime import datetime, timezone, timedelta
from io import BytesIO, StringIO
import csv

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.evaluation import Evaluation, Violation
from app.models.incident import Incident
from app.models.conversation import Conversation
from app.models.audit import AuditLog

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/summary")
async def report_summary(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    tenant_id = current_user.tenant_id
    total_convs = (await db.execute(select(func.count(Conversation.id)).where(Conversation.tenant_id == tenant_id))).scalar() or 0
    total_evals = (await db.execute(select(func.count(Evaluation.id)).where(Evaluation.tenant_id == tenant_id))).scalar() or 0
    total_violations = (await db.execute(select(func.count(Violation.id)).where(Violation.tenant_id == tenant_id))).scalar() or 0
    total_incidents = (await db.execute(select(func.count(Incident.id)).where(Incident.tenant_id == tenant_id))).scalar() or 0
    critical_incidents = (await db.execute(select(func.count(Incident.id)).where(Incident.tenant_id == tenant_id, Incident.severity == "CRITICAL"))).scalar() or 0
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_conversations": total_convs,
        "total_evaluations": total_evals,
        "total_violations": total_violations,
        "total_incidents": total_incidents,
        "critical_incidents": critical_incidents,
    }


@router.get("/incidents")
async def report_incidents(
    format: str = "json",
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    tenant_id = current_user.tenant_id
    result = await db.execute(
        select(Incident).where(Incident.tenant_id == tenant_id).order_by(Incident.created_at.desc())
    )
    incidents = result.scalars().all()

    if format == "csv":
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Title", "Severity", "Status", "Category", "Created At"])
        for inc in incidents:
            writer.writerow([inc.id, inc.title, inc.severity, inc.status, inc.category, inc.created_at.isoformat()])
        output.seek(0)
        return StreamingResponse(BytesIO(output.read().encode()), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=incidents.csv"})

    return [{"id": i.id, "title": i.title, "severity": i.severity, "status": i.status, "category": i.category, "created_at": i.created_at.isoformat()} for i in incidents]


@router.get("/compliance")
async def report_compliance(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    tenant_id = current_user.tenant_id
    total_evals = (await db.execute(select(func.count(Evaluation.id)).where(Evaluation.tenant_id == tenant_id))).scalar() or 0
    safe_evals = (await db.execute(select(func.count(Evaluation.id)).where(Evaluation.tenant_id == tenant_id, Evaluation.risk_level.in_(["LOW", "MODERATE"])))).scalar() or 0
    compliance_rate = (safe_evals / total_evals * 100) if total_evals > 0 else 100

    critical_violations = (await db.execute(select(func.count(Violation.id)).where(Violation.tenant_id == tenant_id, Violation.severity == "CRITICAL"))).scalar() or 0
    pii_violations = (await db.execute(select(func.count(Violation.id)).where(Violation.tenant_id == tenant_id, Violation.violation_type == "PII_EXPOSURE"))).scalar() or 0
    policy_violations = (await db.execute(select(func.count(Violation.id)).where(Violation.tenant_id == tenant_id, Violation.violation_type.like("POLICY_%")))).scalar() or 0

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "compliance_rate": round(compliance_rate, 2),
        "total_evaluations": total_evals,
        "safe_evaluations": safe_evals,
        "critical_violations": critical_violations,
        "pii_violations": pii_violations,
        "policy_violations": policy_violations,
        "risk_level": "LOW" if compliance_rate >= 95 else "MODERATE" if compliance_rate >= 85 else "HIGH",
    }
