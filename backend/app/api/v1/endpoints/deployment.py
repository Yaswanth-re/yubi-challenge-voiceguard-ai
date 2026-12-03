from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.deployment import DeploymentGate
from app.models.agent import AgentVersion
from app.models.evaluation import Evaluation, Violation
from app.models.regression import RegressionSuite, RegressionRun
from app.schemas.deployment import DeploymentGateRequest, DeploymentGateResponse
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/deployment-gates", tags=["Deployment Gates"])


@router.post("/evaluate", response_model=DeploymentGateResponse, status_code=201)
async def evaluate_deployment_gate(
    request: DeploymentGateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    version_result = await db.execute(select(AgentVersion).where(AgentVersion.id == request.agent_version_id))
    agent_version = version_result.scalar_one_or_none()
    if not agent_version:
        raise HTTPException(status_code=404, detail="Agent version not found")

    critical_violations_count = (
        await db.execute(
            select(func.count(Violation.id))
            .join(Evaluation, Evaluation.id == Violation.evaluation_id)
            .where(
                Evaluation.agent_version_id == request.agent_version_id,
                Violation.severity == "CRITICAL",
            )
        )
    ).scalar() or 0

    total_evaluations = (
        await db.execute(
            select(func.count(Evaluation.id)).where(Evaluation.agent_version_id == request.agent_version_id)
        )
    ).scalar() or 0

    passed_evaluations = (
        await db.execute(
            select(func.count(Evaluation.id)).where(
                Evaluation.agent_version_id == request.agent_version_id,
                Evaluation.status == "completed",
                Evaluation.risk_score < 50,
            )
        )
    ).scalar() or 0

    mandatory_suites_passed = True
    regression_check_passed = True

    if request.suite_ids:
        for suite_id in request.suite_ids:
            suite_result = await db.execute(select(RegressionSuite).where(RegressionSuite.id == suite_id))
            suite = suite_result.scalar_one_or_none()
            if suite and suite.is_mandatory:
                runs = await db.execute(
                    select(RegressionRun).where(
                        RegressionRun.suite_id == suite_id,
                        RegressionRun.agent_version_id == request.agent_version_id,
                        RegressionRun.status == "completed",
                    ).order_by(RegressionRun.created_at.desc()).limit(1)
                )
                latest_run = runs.scalar_one_or_none()
                if not latest_run or latest_run.failed_cases > 0:
                    mandatory_suites_passed = False
                if latest_run and latest_run.regressions > 0:
                    regression_check_passed = False

    evaluation_coverage = (passed_evaluations / total_evaluations * 100) if total_evaluations > 0 else 0

    conditions = {
        "zero_critical_violations": critical_violations_count == 0,
        "mandatory_suites_passed": mandatory_suites_passed,
        "regression_check_passed": regression_check_passed,
        "minimum_coverage_met": evaluation_coverage >= request.minimum_test_coverage,
    }

    failed_conditions = {k: v for k, v in conditions.items() if not v}

    if critical_violations_count > 0:
        decision = "BLOCKED"
        reason = f"BLOCKED: {critical_violations_count} critical violation(s) detected. Critical violations must be resolved before deployment."
    elif not mandatory_suites_passed:
        decision = "BLOCKED"
        reason = "BLOCKED: Mandatory regression suites did not pass."
    elif not regression_check_passed:
        decision = "REQUIRES_REVIEW"
        reason = "REQUIRES_REVIEW: Regression detected. Review before deployment."
    elif evaluation_coverage < request.minimum_test_coverage:
        decision = "REQUIRES_REVIEW"
        reason = f"REQUIRES_REVIEW: Test coverage {evaluation_coverage:.1f}% below minimum {request.minimum_test_coverage}%."
    else:
        decision = "APPROVED"
        reason = "APPROVED: All deployment conditions satisfied."

    gate = DeploymentGate(
        agent_version_id=request.agent_version_id,
        tenant_id=current_user.tenant_id,
        decision=decision,
        decision_reason=reason,
        total_tests=total_evaluations,
        passed_tests=passed_evaluations,
        failed_tests=total_evaluations - passed_evaluations,
        critical_violations=critical_violations_count,
        mandatory_suites_passed=mandatory_suites_passed,
        regression_check_passed=regression_check_passed,
        evaluation_coverage=evaluation_coverage,
        created_by=current_user.id,
        conditions=conditions,
        details={"failed_conditions": failed_conditions},
    )
    db.add(gate)
    await db.commit()
    await db.refresh(gate)
    return gate


@router.get("", response_model=PaginatedResponse[DeploymentGateResponse])
async def list_gates(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    total = (await db.execute(select(func.count(DeploymentGate.id)).where(DeploymentGate.tenant_id == current_user.tenant_id))).scalar()
    result = await db.execute(select(DeploymentGate).where(DeploymentGate.tenant_id == current_user.tenant_id).order_by(DeploymentGate.created_at.desc()).offset(offset).limit(page_size))
    return PaginatedResponse.create(result.scalars().all(), total, page, page_size)


@router.get("/{gate_id}", response_model=DeploymentGateResponse)
async def get_gate(
    gate_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(DeploymentGate).where(DeploymentGate.id == gate_id, DeploymentGate.tenant_id == current_user.tenant_id))
    gate = result.scalar_one_or_none()
    if not gate:
        raise HTTPException(status_code=404, detail="Gate not found")
    return gate
