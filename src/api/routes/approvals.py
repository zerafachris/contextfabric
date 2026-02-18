"""Approval workflow API routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.config.database import get_db
from src.api.dependencies import get_current_user
from src.models.user import User
from src.models.approval import Approval, ApprovalStatus
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


class ApprovalRequest(BaseModel):
    """Approval request model."""

    repository_id: Optional[int] = None
    tool_name: str
    tool_call: dict
    reason: Optional[str] = None


class ApprovalResponse(BaseModel):
    """Approval response model."""

    id: int
    request_id: str
    user_id: int
    repository_id: Optional[int]
    tool_name: str
    tool_call: dict
    status: ApprovalStatus
    created_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class ApprovalAction(BaseModel):
    """Approval action request."""

    action: ApprovalStatus  # APPROVED or DENIED
    notes: Optional[str] = None


@router.post("", response_model=ApprovalResponse)
async def create_approval_request(
    request_data: ApprovalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create an approval request."""
    import uuid

    approval = Approval(
        request_id=str(uuid.uuid4()),
        user_id=current_user.id,
        repository_id=request_data.repository_id,
        tool_name=request_data.tool_name,
        tool_call=request_data.tool_call,
        reason=request_data.reason,
        status=ApprovalStatus.PENDING,
    )

    db.add(approval)
    db.commit()
    db.refresh(approval)

    return approval


@router.get("", response_model=List[ApprovalResponse])
async def list_approvals(
    status: Optional[ApprovalStatus] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List approval requests."""
    query = db.query(Approval)

    if status:
        query = query.filter(Approval.status == status)
    else:
        # Default: show pending and user's own requests
        query = query.filter(
            (Approval.status == ApprovalStatus.PENDING) |
            (Approval.user_id == current_user.id)
        )

    approvals = query.order_by(Approval.created_at.desc()).all()
    return approvals


@router.get("/{request_id}", response_model=ApprovalResponse)
async def get_approval(
    request_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get an approval request by ID."""
    approval = db.query(Approval).filter(Approval.request_id == request_id).first()

    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found")

    return approval


@router.post("/{request_id}/action")
async def approve_or_deny(
    request_id: str,
    action_data: ApprovalAction,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Approve or deny an approval request."""
    approval = db.query(Approval).filter(Approval.request_id == request_id).first()

    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found")

    if approval.status != ApprovalStatus.PENDING:
        raise HTTPException(status_code=400, detail="Approval request is not pending")

    # Check if user has permission to approve
    # In a real implementation, check if user is in approver group
    if current_user.role not in ["admin", "tech_lead", "staff"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    approval.status = action_data.action
    approval.approver_id = current_user.id
    approval.approver_notes = action_data.notes

    db.commit()

    return {"message": f"Approval request {action_data.action.value}"}

