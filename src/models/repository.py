"""Repository model."""

from sqlalchemy import Column, Integer, String, Enum, DateTime, ARRAY
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from src.config.database import Base


class VCSType(str, enum.Enum):
    """Version control system type."""

    GITHUB = "github"
    GITLAB = "gitlab"


class Repository(Base):
    """Repository model for tracking connected repositories."""

    __tablename__ = "repositories"

    id = Column(Integer, primary_key=True, index=True)
    vcs_type = Column(Enum(VCSType), nullable=False)
    repo_path = Column(String, nullable=False, index=True)  # e.g., "owner/repo" for GitHub
    repo_url = Column(String, nullable=True)
    connected_at = Column(DateTime(timezone=True), server_default=func.now())
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    agents_md_paths = Column(ARRAY(String), default=list)  # Paths to AGENTS.md files found

    # Relationships
    policies = relationship("Policy", back_populates="repository")
    audit_logs = relationship("AuditLog", back_populates="repository")

    def __repr__(self) -> str:
        return f"<Repository(id={self.id}, repo_path={self.repo_path})>"

