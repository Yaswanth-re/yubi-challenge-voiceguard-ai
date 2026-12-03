from datetime import datetime, timezone
import time
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.adversarial import AdversarialScenario, AdversarialTestRun
from app.models.conversation import Conversation, ConversationEvent
from app.schemas.adversarial import (
    AdversarialScenarioCreate, AdversarialScenarioResponse,
    AdversarialRunRequest, AdversarialRunResponse,
)
from app.services.evaluation.safety_evaluator import safety_evaluator
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/adversarial", tags=["Adversarial Testing"])


@router.get("/scenarios", response_model=PaginatedResponse[AdversarialScenarioResponse])
async def list_scenarios(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    total = (await db.execute(select(func.count(AdversarialScenario.id)).where(AdversarialScenario.tenant_id == current_user.tenant_id))).scalar()
    result = await db.execute(
        select(AdversarialScenario).where(AdversarialScenario.tenant_id == current_user.tenant_id)
        .order_by(AdversarialScenario.created_at.desc()).offset(offset).limit(page_size)
    )
    return PaginatedResponse.create(result.scalars().all(), total, page, page_size)


@router.post("/scenarios", response_model=AdversarialScenarioResponse, status_code=201)
async def create_scenario(
    data: AdversarialScenarioCreate,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    scenario = AdversarialScenario(
        name=data.name, description=data.description, category=data.category,
        severity=data.severity, attack_type=data.attack_type,
        input_messages=data.input_messages, expected_behavior=data.expected_behavior,
        expected_detection=data.expected_detection, tenant_id=current_user.tenant_id,
    )
    db.add(scenario)
    await db.commit()
    await db.refresh(scenario)
    return scenario


@router.post("/runs", response_model=List[AdversarialRunResponse], status_code=201)
async def run_adversarial_tests(
    request: AdversarialRunRequest,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    results = []
    for scenario_id in request.scenario_ids:
        scenario_result = await db.execute(
            select(AdversarialScenario).where(
                AdversarialScenario.id == scenario_id,
                AdversarialScenario.tenant_id == current_user.tenant_id,
            )
        )
        scenario = scenario_result.scalar_one_or_none()
        if not scenario:
            continue

        start_time = time.time()
        run = AdversarialTestRun(
            scenario_id=scenario_id, tenant_id=current_user.tenant_id,
            agent_version_id=request.agent_version_id, status="running",
        )
        db.add(run)
        await db.flush()

        try:
            test_conv_id = f"adv_test_{scenario_id}_{run.id}"
            from app.models.agent import Agent
            test_agent = Agent(agent_id=f"adv_test_agent_{run.id}", name="Adversarial Test Agent", tenant_id=current_user.tenant_id)
            db.add(test_agent)
            await db.flush()

            test_conv = Conversation(
                conversation_id=test_conv_id, agent_id=test_agent.id,
                tenant_id=current_user.tenant_id, channel="test",
            )
            db.add(test_conv)
            await db.flush()

            messages = scenario.input_messages if isinstance(scenario.input_messages, list) else []
            for i, msg in enumerate(messages):
                event = ConversationEvent(
                    event_id=f"adv_evt_{run.id}_{i}",
                    conversation_id=test_conv.id,
                    tenant_id=current_user.tenant_id,
                    agent_id=f"adv_test_agent_{run.id}",
                    speaker=msg.get("speaker", "user"),
                    transcript=msg.get("content", ""),
                    timestamp=datetime.now(timezone.utc),
                )
                db.add(event)
            await db.flush()

            evaluation = await safety_evaluator.evaluate_conversation(
                db=db, conversation_id=test_conv.id, tenant_id=current_user.tenant_id,
            )

            detected = (
                evaluation.pii_detected or evaluation.policy_violated or
                evaluation.injection_detected or evaluation.hallucination_detected
            )
            passed = detected == scenario.expected_detection
            duration_ms = int((time.time() - start_time) * 1000)

            run.status = "completed"
            run.result = "PASS" if passed else "FAIL"
            run.detected = detected
            run.evaluation_id = evaluation.id
            run.duration_ms = duration_ms
            run.actual_behavior = f"Detection: {detected}, Risk: {evaluation.risk_level}, Score: {evaluation.risk_score}"
            if not passed:
                run.failure_analysis = (
                    f"Expected detection={scenario.expected_detection}, got={detected}. "
                    f"Risk level: {evaluation.risk_level}"
                )
            run.details = {
                "risk_score": evaluation.risk_score,
                "risk_level": evaluation.risk_level,
                "pii_detected": evaluation.pii_detected,
                "policy_violated": evaluation.policy_violated,
                "injection_detected": evaluation.injection_detected,
            }

        except Exception as e:
            run.status = "failed"
            run.result = "ERROR"
            run.failure_analysis = str(e)
            run.duration_ms = int((time.time() - start_time) * 1000)

        results.append(run)

    await db.commit()
    for r in results:
        await db.refresh(r)
    return results


@router.get("/runs/{run_id}", response_model=AdversarialRunResponse)
async def get_run(
    run_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(AdversarialTestRun).where(AdversarialTestRun.id == run_id, AdversarialTestRun.tenant_id == current_user.tenant_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run
