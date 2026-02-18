"""User model."""

from sqlalchemy import Column, Integer, String, ARRAY, DateTime, Boolean
from sqlalchemy.sql import func
from datetime import datetime

from src.config.database import Base


class User(Base):
    """User model for authentication and authorization."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    role = Column(String, nullable=False, default="developer")  # developer, contractor, junior, staff, admin
    groups = Column(ARRAY(String), default=list)  # e.g., ["contractors", "backend_team"]
    api_key_hash = Column(String, nullable=True)  # For Phase 1 API key auth
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"

