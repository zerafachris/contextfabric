"""FastAPI dependencies for authentication and database."""

from typing import Optional
from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session

from src.config.database import get_db
from src.models.user import User
from src.services.auth_service import AuthService


async def get_current_user(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> User:
    """Dependency to get current authenticated user.

    Args:
        x_api_key: API key from header
        db: Database session

    Returns:
        Authenticated user

    Raises:
        HTTPException: If authentication fails
    """
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key required")

    auth_service = AuthService()
    user = await auth_service.authenticate_api_key(x_api_key)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return user

