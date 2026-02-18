"""Policy model."""

from sqlalchemy import Column, Integer, String, Text, Enum, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from src.config.database import Base


class PolicyScope(str, enum.Enum):
    """Policy scope enumeration."""

    GLOBAL = "global"
    REPOSITORY = "repository"
    DIRECTORY = "directory"


class PolicyPriority(str, enum.Enum):
    """Policy priority enumeration (restrictive > permissive)."""

    RESTRICTIVE = "restrictive"
    PERMISSIVE = "permissive"


class Policy(Base):
    """Policy model for storing context rules and firewall rules."""

    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)
    scope = Column(Enum(PolicyScope), nullable=False, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id"), nullable=True, index=True)
    directory_path = Column(String, nullable=True)  # e.g., "/billing" for directory-scoped policies
    priority = Column(Enum(PolicyPriority), nullable=False, default=PolicyPriority.PERMISSIVE)
    content = Column(JSON, nullable=False)  # YAML/JSON policy content
    version = Column(Integer, default=1)  # Policy versioning
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    repository = relationship("Repository", back_populates="policies")
    creator = relationship("User")

    def __repr__(self) -> str:
        return f"<Policy(id={self.id}, scope={self.scope}, version={self.version})>"

