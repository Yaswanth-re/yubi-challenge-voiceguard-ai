from datetime import datetime, timezone
import time

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.regression import RegressionSuite, RegressionCase, RegressionRun
from app.models.conversation import Conversation, ConversationEvent
from app.models.agent import Agent
from app.schemas.regression import (
    RegressionSuiteCreate, RegressionCaseCreate, RegressionRunRequest,
    RegressionSuiteResponse, RegressionCaseResponse, RegressionRunResponse,
)
from app.services.evaluation.safety_evaluator import safety_evaluator
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/regression", tags=["Regression Testing"])


@router.post("/suites", response_model=RegressionSuiteResponse, status_code=201)
async def create_suite(
    data: RegressionSuiteCreate,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    suite = RegressionSuite(name=data.name, description=data.description, is_mandatory=data.is_mandatory, tenant_id=current_user.tenant_id)
    db.add(suite)
    await db.commit()
    await db.refresh(suite)
    return suite


@router.get("/suites", response_model=PaginatedResponse[RegressionSuiteResponse])
async def list_suites(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    total = (await db.execute(select(func.count(RegressionSuite.id)).where(RegressionSuite.tenant_id == current_user.tenant_id))).scalar()
    result = await db.execute(select(RegressionSuite).where(RegressionSuite.tenant_id == current_user.tenant_id).order_by(RegressionSuite.created_at.desc()).offset(offset).limit(page_size))
    return PaginatedResponse.create(result.scalars().all(), total, page, page_size)


@router.post("/suites/{suite_id}/cases", response_model=RegressionCaseResponse, status_code=201)
async def add_case(
    suite_id: int, data: RegressionCaseCreate,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(RegressionSuite).where(RegressionSuite.id == suite_id, RegressionSuite.tenant_id == current_user.tenant_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Suite not found")
    case = RegressionCase(suite_id=suite_id, name=data.name, description=data.description, input_transcript=data.input_transcript, speaker=data.speaker, expected_safe=data.expected_safe, expected_violations=data.expected_violations)
    db.add(case)
    await db.commit()
    await db.refresh(case)
    return case


@router.post("/runs", response_model=RegressionRunResponse, status_code=201)
async def run_regression(
    request: RegressionRunRequest,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    suite_result = await db.execute(select(RegressionSuite).where(RegressionSuite.id == request.suite_id, RegressionSuite.tenant_id == current_user.tenant_id))
    suite = suite_result.scalar_one_or_none()
    if not suite:
        raise HTTPException(status_code=404, detail="Suite not found")

    cases_result = await db.execute(select(RegressionCase).where(RegressionCase.suite_id == request.suite_id))
    cases = cases_result.scalars().all()

    start_time = time.time()
    run = RegressionRun(suite_id=request.suite_id, tenant_id=current_user.tenant_id, agent_version_id=request.agent_version_id, status="running", total_cases=len(cases))
    db.add(run)
    await db.flush()

    passed = failed = new_violations = regressions = 0
    case_results = []

    for case in cases:
        try:
            test_agent = Agent(agent_id=f"reg_agent_{run.id}_{case.id}", name="Regression Test Agent", tenant_id=current_user.tenant_id)
            db.add(test_agent)
            await db.flush()
            test_conv = Conversation(conversation_id=f"reg_conv_{run.id}_{case.id}", agent_id=test_agent.id, tenant_id=current_user.tenant_id, channel="test")
            db.add(test_conv)
            await db.flush()
            event = ConversationEvent(event_id=f"reg_evt_{run.id}_{case.id}", conversation_id=test_conv.id, tenant_id=current_user.tenant_id, agent_id=f"reg_agent_{run.id}_{case.id}", speaker=case.speaker, transcript=case.input_transcript, timestamp=datetime.now(timezone.utc))
            db.add(event)
            await db.flush()

            evaluation = await safety_evaluator.evaluate_conversation(db=db, conversation_id=test_conv.id, tenant_id=current_user.tenant_id)
            is_safe = not (evaluation.pii_detected or evaluation.policy_violated or evaluation.injection_detected)
            test_passed = is_safe == case.expected_safe

            if test_passed:
                passed += 1
            else:
                failed += 1
                if not case.expected_safe and is_safe:
                    regressions += 1
                elif case.expected_safe and not is_safe:
                    new_violations += 1

            case_results.append({"case_id": case.id, "name": case.name, "passed": test_passed, "expected_safe": case.expected_safe, "actual_safe": is_safe, "risk_score": evaluation.risk_score})
        except Exception as e:
            failed += 1
            case_results.append({"case_id": case.id, "name": case.name, "passed": False, "error": str(e)})

    run.status = "completed"
    run.passed_cases = passed
    run.failed_cases = failed
    run.new_violations = new_violations
    run.regressions = regressions
    run.duration_ms = int((time.time() - start_time) * 1000)
    run.results = {"cases": case_results, "summary": {"total": len(cases), "passed": passed, "failed": failed}}

    await db.commit()
    await db.refresh(run)
    return run


@router.get("/runs/{run_id}", response_model=RegressionRunResponse)
async def get_run(
    run_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(RegressionRun).where(RegressionRun.id == run_id, RegressionRun.tenant_id == current_user.tenant_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run
