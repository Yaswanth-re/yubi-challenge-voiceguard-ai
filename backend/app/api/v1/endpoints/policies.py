from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.models.user import User
from app.models.policy import Policy, PolicyVersion
from app.schemas.policy import PolicyCreate, PolicyUpdate, PolicyResponse, PolicyVersionResponse
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/policies", tags=["Policies"])


@router.get("", response_model=PaginatedResponse[PolicyResponse])
async def list_policies(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    total = (await db.execute(select(func.count(Policy.id)).where(Policy.tenant_id == current_user.tenant_id))).scalar()
    result = await db.execute(
        select(Policy).where(Policy.tenant_id == current_user.tenant_id)
        .order_by(Policy.created_at.desc()).offset(offset).limit(page_size)
    )
    return PaginatedResponse.create(result.scalars().all(), total, page, page_size)


@router.post("", response_model=PolicyResponse, status_code=201)
async def create_policy(
    data: PolicyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("ADMIN", "SECURITY_ANALYST")),
):
    policy = Policy(
        name=data.name, description=data.description, category=data.category,
        severity=data.severity, is_mandatory=data.is_mandatory,
        tenant_id=current_user.tenant_id, rules=data.rules,
    )
    db.add(policy)
    await db.flush()
    pv = PolicyVersion(policy_id=policy.id, version=1, rules=data.rules, change_description="Initial version", created_by=current_user.id)
    db.add(pv)
    await db.commit()
    await db.refresh(policy)
    return policy


@router.put("/{policy_id}", response_model=PolicyResponse)
async def update_policy(
    policy_id: int, data: PolicyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("ADMIN", "SECURITY_ANALYST")),
):
    result = await db.execute(select(Policy).where(Policy.id == policy_id, Policy.tenant_id == current_user.tenant_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    if data.name is not None: policy.name = data.name
    if data.description is not None: policy.description = data.description
    if data.category is not None: policy.category = data.category
    if data.severity is not None: policy.severity = data.severity
    if data.is_active is not None: policy.is_active = data.is_active
    if data.is_mandatory is not None: policy.is_mandatory = data.is_mandatory
    if data.rules is not None:
        policy.rules = data.rules
        policy.current_version += 1
        pv = PolicyVersion(policy_id=policy.id, version=policy.current_version, rules=data.rules,
                           change_description=data.change_description, created_by=current_user.id)
        db.add(pv)

    await db.commit()
    await db.refresh(policy)
    return policy


@router.get("/{policy_id}/versions", response_model=list[PolicyVersionResponse])
async def get_policy_versions(
    policy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Policy).where(Policy.id == policy_id, Policy.tenant_id == current_user.tenant_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Policy not found")
    versions = await db.execute(select(PolicyVersion).where(PolicyVersion.policy_id == policy_id).order_by(PolicyVersion.version.desc()))
    return versions.scalars().all()
