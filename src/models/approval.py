"""Approval model for human-in-the-loop workflow."""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from src.config.database import Base


class ApprovalStatus(str, enum.Enum):
    """Approval status enumeration."""

    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"


class Approval(Base):
    """Approval model for high-risk action approvals."""

    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(String, unique=True, index=True, nullable=False)  # Unique request identifier
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # User requesting approval
    repository_id = Column(Integer, ForeignKey("repositories.id"), nullable=True)
    tool_name = Column(String, nullable=False)
    tool_call = Column(JSON, nullable=False)  # The tool call that requires approval
    reason = Column(Text, nullable=True)  # Reason for requiring approval
    approver_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # User who approved/denied
    status = Column(Enum(ApprovalStatus), nullable=False, default=ApprovalStatus.PENDING, index=True)
    approver_notes = Column(Text, nullable=True)  # Notes from approver
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)  # Optional expiration

    # Relationships
    requester = relationship("User", foreign_keys=[user_id])
    approver = relationship("User", foreign_keys=[approver_id])
    repository = relationship("Repository")

    def __repr__(self) -> str:
        return f"<Approval(id={self.id}, request_id={self.request_id}, status={self.status})>"

