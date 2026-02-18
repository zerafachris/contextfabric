"""Audit log model."""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from src.config.database import Base


class AuditAction(str, enum.Enum):
    """Audit action types."""

    TOOL_CALL = "tool_call"
    CONTEXT_REQUEST = "context_request"
    POLICY_UPDATE = "policy_update"
    FIREWALL_BLOCK = "firewall_block"
    APPROVAL_REQUEST = "approval_request"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"


class AuditLog(Base):
    """Audit log model for tracking all agent actions."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id"), nullable=True, index=True)
    action = Column(Enum(AuditAction), nullable=False, index=True)
    tool_name = Column(String, nullable=True)  # Name of the tool called
    tool_call = Column(JSON, nullable=True)  # Full tool call parameters
    context_request = Column(Text, nullable=True)  # Context request details
    result = Column(JSON, nullable=True)  # Result of the action
    extra_metadata = Column(JSON, nullable=True)  # Additional metadata (renamed to avoid SQLAlchemy conflict)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Relationships
    user = relationship("User")
    repository = relationship("Repository")

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, action={self.action}, timestamp={self.timestamp})>"

