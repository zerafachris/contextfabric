"""RBAC service for role-based access control and context masking."""

from typing import Dict, Any
from sqlalchemy.orm import Session

from src.models.user import User
from src.models.repository import Repository


class RBACService:
    """Service for role-based access control."""

    async def apply_context_masking(
        self,
        user: User,
        context: Dict[str, Any],
        repository: Repository,
    ) -> Dict[str, Any]:
        """Apply context masking based on user role and groups.

        Args:
            user: User model
            context: Context dictionary
            repository: Repository model

        Returns:
            Filtered context dictionary
        """
        filtered_context = context.copy()

        # Apply role-based filtering
        if user.role == "contractor":
            # Contractors: Filter out sensitive file paths
            filtered_context = self._filter_sensitive_paths(filtered_context)

        if user.role == "junior":
            # Junior developers: Inject mentorship mode instructions
            filtered_context = self._inject_mentorship_mode(filtered_context)

        # Apply group-based filtering
        if "contractors" in (user.groups or []):
            filtered_context = self._filter_sensitive_paths(filtered_context)

        return filtered_context

    def _filter_sensitive_paths(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Filter out sensitive file paths from context.

        Args:
            context: Context dictionary

        Returns:
            Filtered context
        """
        # Remove references to sensitive paths
        # This is a simplified implementation
        sensitive_patterns = [
            "proprietary_algo",
            "secret",
            "internal",
            "confidential",
        ]

        # Filter file references in context
        if "files" in context:
            files = context["files"]
            if isinstance(files, list):
                context["files"] = [
                    f for f in files
                    if not any(pattern in str(f) for pattern in sensitive_patterns)
                ]

        return context

    def _inject_mentorship_mode(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Inject mentorship mode instructions for junior developers.

        Args:
            context: Context dictionary

        Returns:
            Context with mentorship instructions
        """
        mentorship_instruction = {
            "instruction": "Explain your reasoning before generating code. Include comments explaining the approach.",
            "severity": "INFO",
        }

        if "global" not in context:
            context["global"] = []

        if not isinstance(context["global"], list):
            context["global"] = [context["global"]]

        context["global"].insert(0, mentorship_instruction)

        return context

