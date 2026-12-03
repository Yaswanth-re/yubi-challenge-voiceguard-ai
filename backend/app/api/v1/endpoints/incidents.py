from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.incident import Incident, IncidentHistory
from app.schemas.incident import IncidentUpdate, IncidentResponse, IncidentDetailResponse, IncidentHistoryResponse
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("", response_model=PaginatedResponse[IncidentResponse])
async def list_incidents(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    severity: Optional[str] = None, status: Optional[str] = None,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    filters = [Incident.tenant_id == current_user.tenant_id]
    if severity:
        filters.append(Incident.severity == severity.upper())
    if status:
        filters.append(Incident.status == status.upper())

    offset = (page - 1) * page_size
    total = (await db.execute(select(func.count(Incident.id)).where(*filters))).scalar()
    result = await db.execute(
        select(Incident).where(*filters).order_by(Incident.created_at.desc()).offset(offset).limit(page_size)
    )
    return PaginatedResponse.create(result.scalars().all(), total, page, page_size)


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
async def get_incident(
    incident_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Incident).where(Incident.id == incident_id, Incident.tenant_id == current_user.tenant_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    history_result = await db.execute(select(IncidentHistory).where(IncidentHistory.incident_id == incident_id).order_by(IncidentHistory.created_at))
    incident.history = history_result.scalars().all()
    return incident


@router.patch("/{incident_id}", response_model=IncidentResponse)
async def update_incident(
    incident_id: int, data: IncidentUpdate,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Incident).where(Incident.id == incident_id, Incident.tenant_id == current_user.tenant_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    changes = []
    if data.status and data.status != incident.status:
        changes.append(IncidentHistory(incident_id=incident_id, action="STATUS_CHANGE", old_value=incident.status, new_value=data.status, performed_by=current_user.id))
        incident.status = data.status
    if data.severity and data.severity != incident.severity:
        changes.append(IncidentHistory(incident_id=incident_id, action="SEVERITY_CHANGE", old_value=incident.severity, new_value=data.severity, performed_by=current_user.id))
        incident.severity = data.severity
    if data.assigned_to is not None:
        changes.append(IncidentHistory(incident_id=incident_id, action="ASSIGNED", new_value=str(data.assigned_to), performed_by=current_user.id))
        incident.assigned_to = data.assigned_to
    if data.resolution_notes:
        incident.resolution_notes = data.resolution_notes
        changes.append(IncidentHistory(incident_id=incident_id, action="NOTE_ADDED", notes=data.resolution_notes, performed_by=current_user.id))

    for change in changes:
        db.add(change)
    await db.commit()
    await db.refresh(incident)
    return incident


@router.get("/{incident_id}/history", response_model=list[IncidentHistoryResponse])
async def get_incident_history(
    incident_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Incident).where(Incident.id == incident_id, Incident.tenant_id == current_user.tenant_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Incident not found")
    history = await db.execute(select(IncidentHistory).where(IncidentHistory.incident_id == incident_id).order_by(IncidentHistory.created_at))
    return history.scalars().all()
