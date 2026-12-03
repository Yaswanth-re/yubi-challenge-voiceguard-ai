from datetime import datetime, timezone, timedelta
from typing import Dict, Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.conversation import Conversation, ConversationEvent
from app.models.evaluation import Evaluation, Violation
from app.models.incident import Incident
from app.schemas.dashboard import DashboardOverview, AnalyticsData, PerformanceData

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverview)
async def dashboard_overview(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    tenant_id = current_user.tenant_id

    total_convs = (await db.execute(select(func.count(Conversation.id)).where(Conversation.tenant_id == tenant_id))).scalar() or 0
    total_evals = (await db.execute(select(func.count(Evaluation.id)).where(Evaluation.tenant_id == tenant_id))).scalar() or 0
    total_violations = (await db.execute(select(func.count(Violation.id)).where(Violation.tenant_id == tenant_id))).scalar() or 0
    critical_incidents = (await db.execute(select(func.count(Incident.id)).where(Incident.tenant_id == tenant_id, Incident.severity == "CRITICAL", Incident.status == "OPEN"))).scalar() or 0

    completed_evals = (await db.execute(select(func.count(Evaluation.id)).where(Evaluation.tenant_id == tenant_id, Evaluation.status == "completed"))).scalar() or 0
    success_rate = (completed_evals / total_evals * 100) if total_evals > 0 else 0

    avg_latency_result = await db.execute(select(func.avg(Evaluation.evaluation_duration_ms)).where(Evaluation.tenant_id == tenant_id, Evaluation.evaluation_duration_ms.isnot(None)))
    avg_latency = float(avg_latency_result.scalar() or 0)

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    events_today = (await db.execute(select(func.count(ConversationEvent.id)).where(ConversationEvent.tenant_id == tenant_id, ConversationEvent.created_at >= today_start))).scalar() or 0

    recent_incidents_result = await db.execute(
        select(Incident).where(Incident.tenant_id == tenant_id).order_by(Incident.created_at.desc()).limit(10)
    )
    recent_incidents = [
        {"id": i.id, "title": i.title, "severity": i.severity, "status": i.status, "created_at": i.created_at.isoformat()}
        for i in recent_incidents_result.scalars().all()
    ]

    # Last 7 days violation trend
    violation_trends = []
    for days_ago in range(6, -1, -1):
        day = datetime.now(timezone.utc) - timedelta(days=days_ago)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        count = (await db.execute(
            select(func.count(Violation.id)).where(Violation.evaluation_id.in_(
                select(Evaluation.id).where(Evaluation.tenant_id == tenant_id, Evaluation.created_at >= day_start, Evaluation.created_at < day_end)
            ))
        )).scalar() or 0
        violation_trends.append({"date": day.strftime("%Y-%m-%d"), "count": count})

    risk_counts = {"LOW": 0, "MODERATE": 0, "HIGH": 0, "CRITICAL": 0}
    risk_result = await db.execute(select(Evaluation.risk_level, func.count(Evaluation.id)).where(Evaluation.tenant_id == tenant_id, Evaluation.risk_level.isnot(None)).group_by(Evaluation.risk_level))
    for level, count in risk_result.all():
        if level in risk_counts:
            risk_counts[level] = count

    return DashboardOverview(
        total_conversations=total_convs, total_evaluations=total_evals,
        total_violations=total_violations, critical_incidents=critical_incidents,
        evaluation_success_rate=round(success_rate, 1), avg_processing_latency_ms=round(avg_latency, 1),
        events_today=events_today, recent_incidents=recent_incidents,
        violation_trends=violation_trends, risk_distribution=risk_counts,
    )


@router.get("/analytics", response_model=AnalyticsData)
async def dashboard_analytics(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    tenant_id = current_user.tenant_id

    violation_dist: Dict[str, int] = {}
    vtype_result = await db.execute(
        select(Violation.violation_type, func.count(Violation.id))
        .where(Violation.tenant_id == tenant_id).group_by(Violation.violation_type)
    )
    for vtype, count in vtype_result.all():
        violation_dist[vtype] = count

    risk_dist: Dict[str, int] = {}
    risk_result = await db.execute(
        select(Evaluation.risk_level, func.count(Evaluation.id))
        .where(Evaluation.tenant_id == tenant_id, Evaluation.risk_level.isnot(None)).group_by(Evaluation.risk_level)
    )
    for level, count in risk_result.all():
        risk_dist[level] = count

    p50 = (await db.execute(text(f"SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY evaluation_duration_ms) FROM evaluations WHERE tenant_id = {tenant_id}"))).scalar() or 0
    p95 = (await db.execute(text(f"SELECT percentile_cont(0.95) WITHIN GROUP (ORDER BY evaluation_duration_ms) FROM evaluations WHERE tenant_id = {tenant_id}"))).scalar() or 0
    p99 = (await db.execute(text(f"SELECT percentile_cont(0.99) WITHIN GROUP (ORDER BY evaluation_duration_ms) FROM evaluations WHERE tenant_id = {tenant_id}"))).scalar() or 0

    time_trends = []
    for days_ago in range(29, -1, -1):
        day = datetime.now(timezone.utc) - timedelta(days=days_ago)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        evals = (await db.execute(select(func.count(Evaluation.id)).where(Evaluation.tenant_id == tenant_id, Evaluation.created_at >= day_start, Evaluation.created_at < day_end))).scalar() or 0
        viols = (await db.execute(select(func.count(Violation.id)).where(Violation.tenant_id == tenant_id, Violation.created_at >= day_start, Violation.created_at < day_end))).scalar() or 0
        time_trends.append({"date": day.strftime("%Y-%m-%d"), "evaluations": evals, "violations": viols})

    return AnalyticsData(
        violation_distribution=violation_dist, risk_distribution=risk_dist,
        processing_latency={"p50": float(p50), "p95": float(p95), "p99": float(p99)},
        time_trends=time_trends,
    )


@router.get("/violations")
async def dashboard_violations(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    tenant_id = current_user.tenant_id
    result = await db.execute(
        select(Violation).where(Violation.tenant_id == tenant_id)
        .order_by(Violation.created_at.desc()).limit(50)
    )
    violations = result.scalars().all()
    return [{"id": v.id, "type": v.violation_type, "severity": v.severity, "description": v.description, "confidence": v.confidence, "created_at": v.created_at.isoformat()} for v in violations]


@router.get("/performance", response_model=PerformanceData)
async def dashboard_performance(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    tenant_id = current_user.tenant_id
    p50 = (await db.execute(text(f"SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY evaluation_duration_ms) FROM evaluations WHERE tenant_id = {tenant_id}"))).scalar() or 0
    p95 = (await db.execute(text(f"SELECT percentile_cont(0.95) WITHIN GROUP (ORDER BY evaluation_duration_ms) FROM evaluations WHERE tenant_id = {tenant_id}"))).scalar() or 0
    p99 = (await db.execute(text(f"SELECT percentile_cont(0.99) WITHIN GROUP (ORDER BY evaluation_duration_ms) FROM evaluations WHERE tenant_id = {tenant_id}"))).scalar() or 0
    return PerformanceData(p50_latency_ms=float(p50), p95_latency_ms=float(p95), p99_latency_ms=float(p99))
