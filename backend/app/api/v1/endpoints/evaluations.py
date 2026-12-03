from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.conversation import Conversation
from app.models.evaluation import Evaluation, EvaluationEvidence, Violation
from app.schemas.evaluation import (
    EvaluationRequest,
    EvaluationResponse,
    EvaluationDetailResponse,
    EvidenceResponse,
    ViolationResponse,
)
from app.services.evaluation.safety_evaluator import safety_evaluator
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/evaluations", tags=["Evaluations"])


@router.post("/run", response_model=EvaluationDetailResponse, status_code=201)
async def run_evaluation(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.conversation_id == request.conversation_id,
            Conversation.tenant_id == current_user.tenant_id,
        )
    )
    conversation = conv_result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        evaluation = await safety_evaluator.evaluate_conversation(
            db=db,
            conversation_id=conversation.id,
            tenant_id=current_user.tenant_id,
            detectors=request.detectors,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")

    evidence_result = await db.execute(
        select(EvaluationEvidence).where(EvaluationEvidence.evaluation_id == evaluation.id)
    )
    violations_result = await db.execute(
        select(Violation).where(Violation.evaluation_id == evaluation.id)
    )

    response = EvaluationDetailResponse.model_validate(evaluation)
    response.evidence = [EvidenceResponse.model_validate(e) for e in evidence_result.scalars().all()]
    response.violations = [ViolationResponse.model_validate(v) for v in violations_result.scalars().all()]
    return response


@router.get("", response_model=PaginatedResponse[EvaluationResponse])
async def list_evaluations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    total_result = await db.execute(
        select(func.count(Evaluation.id)).where(Evaluation.tenant_id == current_user.tenant_id)
    )
    total = total_result.scalar()
    result = await db.execute(
        select(Evaluation)
        .where(Evaluation.tenant_id == current_user.tenant_id)
        .order_by(Evaluation.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    return PaginatedResponse.create(result.scalars().all(), total, page, page_size)


@router.get("/{evaluation_id}", response_model=EvaluationDetailResponse)
async def get_evaluation(
    evaluation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Evaluation).where(
            Evaluation.id == evaluation_id,
            Evaluation.tenant_id == current_user.tenant_id,
        )
    )
    evaluation = result.scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    evidence_result = await db.execute(
        select(EvaluationEvidence).where(EvaluationEvidence.evaluation_id == evaluation.id)
    )
    violations_result = await db.execute(
        select(Violation).where(Violation.evaluation_id == evaluation.id)
    )
    response = EvaluationDetailResponse.model_validate(evaluation)
    response.evidence = [EvidenceResponse.model_validate(e) for e in evidence_result.scalars().all()]
    response.violations = [ViolationResponse.model_validate(v) for v in violations_result.scalars().all()]
    return response
