"""Tool firewall service for intercepting and blocking dangerous tool calls."""

from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

from src.config.settings import settings


class FirewallAction(str, Enum):
    """Firewall action types."""

    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"


@dataclass
class FirewallDecision:
    """Firewall decision result."""

    action: FirewallAction
    reason: str


class FirewallService:
    """Service for tool firewall and interception."""

    def __init__(self):
        """Initialize firewall service."""
        self.enabled = settings.enable_firewall

        # Phase 1: Basic patterns (will be replaced by policy engine in Phase 3)
        self.blocklist_patterns = [
            r"rm -rf",
            r"DROP TABLE",
            r"DELETE FROM",
            r"aws iam",
            r"kubectl delete",
        ]

        self.allowlist_patterns = [
            r"npm test",
            r"git status",
            r"git log",
        ]

    def is_enabled(self) -> bool:
        """Check if firewall is enabled.

        Returns:
            True if firewall is enabled
        """
        return self.enabled

    async def evaluate_tool_call(
        self,
        user_id: Optional[int],
        tool_name: str,
        tool_arguments: Dict[str, Any],
    ) -> FirewallDecision:
        """Evaluate a tool call and return firewall decision.

        Args:
            user_id: User ID
            tool_name: Name of the tool
            tool_arguments: Tool arguments

        Returns:
            Firewall decision
        """
        if not self.enabled:
            return FirewallDecision(action=FirewallAction.ALLOW, reason="Firewall disabled")

        # Phase 1: Simple pattern matching
        # Phase 3: Will use policy engine

        # Check blocklist
        command = str(tool_arguments.get("command", ""))
        for pattern in self.blocklist_patterns:
            if pattern in command:
                return FirewallDecision(
                    action=FirewallAction.BLOCK,
                    reason=f"Command matches blocklist pattern: {pattern}",
                )

        # Check allowlist (if tool is execute_command)
        if tool_name == "execute_command":
            allowed = any(pattern in command for pattern in self.allowlist_patterns)
            if not allowed:
                return FirewallDecision(
                    action=FirewallAction.REQUIRE_APPROVAL,
                    reason="Command not in allowlist",
                )

        return FirewallDecision(action=FirewallAction.ALLOW, reason="Allowed")

    async def request_approval(
        self,
        user_id: int,
        repository_id: Optional[int],
        tool_name: str,
        tool_arguments: Dict[str, Any],
        reason: str,
    ) -> str:
        """Request approval for a tool call.

        Args:
            user_id: User ID
            repository_id: Repository ID
            tool_name: Tool name
            tool_arguments: Tool arguments
            reason: Reason for requiring approval

        Returns:
            Approval request ID
        """
        # Phase 3: Will create Approval record
        # For now, return a placeholder
        import uuid
        return str(uuid.uuid4())

