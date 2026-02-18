"""Audit logging service."""

from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session

from src.models.audit import AuditLog, AuditAction
from src.models.repository import Repository
from src.config.database import get_db_context


class AuditService:
    """Service for audit logging."""

    async def log_tool_call(
        self,
        user_id: int,
        repository_id: Optional[int],
        tool_name: str,
        tool_call: Dict[str, Any],
        result: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log a tool call.

        Args:
            user_id: User ID
            repository_id: Repository ID (optional)
            tool_name: Name of the tool
            tool_call: Tool call arguments
            result: Tool execution result
            metadata: Additional metadata
        """
        with get_db_context() as db:
            audit_log = AuditLog(
                user_id=user_id,
                repository_id=repository_id,
                action=AuditAction.TOOL_CALL,
                tool_name=tool_name,
                tool_call=tool_call,
                result=result,
                extra_metadata=metadata,
            )
            db.add(audit_log)
            db.commit()

    async def log_context_request(
        self,
        user_id: int,
        repository_path: str,
        file_path: str,
        content_length: int,
    ) -> None:
        """Log a context request.

        Args:
            user_id: User ID
            repository_path: Repository path
            file_path: Requested file path
            content_length: Length of content returned
        """
        with get_db_context() as db:
            # Find repository by path
            repo = db.query(Repository).filter(
                Repository.repo_path == repository_path,
            ).first()

            audit_log = AuditLog(
                user_id=user_id,
                repository_id=repo.id if repo else None,
                action=AuditAction.CONTEXT_REQUEST,
                context_request=f"{repository_path}/{file_path}",
                extra_metadata={
                    "file_path": file_path,
                    "content_length": content_length,
                },
            )
            db.add(audit_log)
            db.commit()

    async def log_firewall_block(
        self,
        user_id: int,
        repository_id: Optional[int],
        tool_name: str,
        tool_call: Dict[str, Any],
        reason: str,
    ) -> None:
        """Log a firewall block.

        Args:
            user_id: User ID
            repository_id: Repository ID
            tool_name: Name of the blocked tool
            tool_call: Tool call that was blocked
            reason: Reason for blocking
        """
        with get_db_context() as db:
            audit_log = AuditLog(
                user_id=user_id,
                repository_id=repository_id,
                action=AuditAction.FIREWALL_BLOCK,
                tool_name=tool_name,
                tool_call=tool_call,
                extra_metadata={"reason": reason},
            )
            db.add(audit_log)
            db.commit()

