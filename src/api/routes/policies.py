"""Policy CRUD API routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.config.database import get_db
from src.api.dependencies import get_current_user
from src.models.user import User
from src.models.policy import Policy, PolicyScope, PolicyPriority
from src.core.policy_storage import PolicyStorageService
from src.services.cache_service import CacheService

router = APIRouter(prefix="/api/policies", tags=["policies"])


class PolicyCreate(BaseModel):
    """Policy creation request."""

    scope: PolicyScope
    content: dict
    priority: PolicyPriority = PolicyPriority.PERMISSIVE
    repository_id: Optional[int] = None
    directory_path: Optional[str] = None


class PolicyUpdate(BaseModel):
    """Policy update request."""

    content: dict
    priority: Optional[PolicyPriority] = None


class PolicyResponse(BaseModel):
    """Policy response model."""

    id: int
    scope: PolicyScope
    content: dict
    priority: PolicyPriority
    repository_id: Optional[int]
    directory_path: Optional[str]
    version: int
    is_active: bool

    class Config:
        """Pydantic config."""

        from_attributes = True


@router.post("", response_model=PolicyResponse)
async def create_policy(
    policy_data: PolicyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new policy."""
    storage_service = PolicyStorageService()
    cache_service = CacheService()

    policy = storage_service.create_policy(
        scope=policy_data.scope,
        content=policy_data.content,
        priority=policy_data.priority,
        repository_id=policy_data.repository_id,
        directory_path=policy_data.directory_path,
        created_by=current_user.id,
    )

    # Invalidate cache
    await cache_service.invalidate_on_policy_update(
        repository_id=policy_data.repository_id,
        directory_path=policy_data.directory_path,
    )

    return policy


@router.get("", response_model=List[PolicyResponse])
async def list_policies(
    scope: Optional[PolicyScope] = None,
    repository_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List policies."""
    query = db.query(Policy).filter(Policy.is_active == True)

    if scope:
        query = query.filter(Policy.scope == scope)

    if repository_id:
        query = query.filter(Policy.repository_id == repository_id)

    policies = query.all()
    return policies


@router.get("/{policy_id}", response_model=PolicyResponse)
async def get_policy(
    policy_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a policy by ID."""
    policy = db.query(Policy).filter(Policy.id == policy_id).first()

    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    return policy


@router.put("/{policy_id}", response_model=PolicyResponse)
async def update_policy(
    policy_id: int,
    policy_data: PolicyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a policy."""
    storage_service = PolicyStorageService()
    cache_service = CacheService()

    old_policy = db.query(Policy).filter(Policy.id == policy_id).first()
    if not old_policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    policy = storage_service.update_policy(
        policy_id=policy_id,
        content=policy_data.content,
        priority=policy_data.priority,
    )

    # Invalidate cache
    await cache_service.invalidate_on_policy_update(
        repository_id=old_policy.repository_id,
        directory_path=old_policy.directory_path,
    )

    return policy


@router.delete("/{policy_id}")
async def delete_policy(
    policy_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete (deactivate) a policy."""
    policy = db.query(Policy).filter(Policy.id == policy_id).first()

    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    policy.is_active = False
    db.commit()

    return {"message": "Policy deleted"}


@router.get("/{policy_id}/conflicts")
async def get_policy_conflicts(
    policy_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get conflicts for a policy."""
    storage_service = PolicyStorageService()

    policy = db.query(Policy).filter(Policy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    conflicts = storage_service.detect_conflicts(
        repository_id=policy.repository_id,
        directory_path=policy.directory_path,
    )

    return {
        "conflicts": [
            {
                "policy1_id": c.policy1.id,
                "policy2_id": c.policy2.id,
                "conflict_type": c.conflict_type,
                "description": c.description,
            }
            for c in conflicts
        ]
    }

