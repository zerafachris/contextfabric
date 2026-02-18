"""Policy evaluation engine with severity levels and action types."""

import re
from typing import Dict, Any, List, Optional
from enum import Enum
from dataclasses import dataclass

from src.models.policy import Policy, PolicyScope, PolicyPriority
from src.models.user import User


class Severity(str, Enum):
    """Policy severity levels."""

    CRITICAL = "CRITICAL"
    WARNING = "WARNING"
    INFO = "INFO"


class ActionType(str, Enum):
    """Policy action types."""

    BLOCK = "BLOCK"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    ALLOW = "ALLOW"
    LOG = "LOG"  # Allow but log for audit


@dataclass
class PolicyEvaluationResult:
    """Result of policy evaluation."""

    action: ActionType
    severity: Severity
    reason: str
    rule_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class PolicyEngine:
    """Engine for evaluating policies against tool calls and actions."""

    def __init__(self):
        """Initialize policy engine."""
        pass

    async def evaluate_tool_call(
        self,
        user: User,
        tool_name: str,
        tool_arguments: Dict[str, Any],
        policies: List[Policy],
    ) -> PolicyEvaluationResult:
        """Evaluate a tool call against policies.

        Args:
            user: User making the call
            tool_name: Name of the tool
            tool_arguments: Tool arguments
            policies: List of policies to evaluate

        Returns:
            Policy evaluation result
        """
        # Sort policies by priority (restrictive first) and scope (global -> repo -> dir)
        sorted_policies = sorted(
            policies,
            key=lambda p: (
                p.priority != PolicyPriority.RESTRICTIVE,  # Restrictive first
                p.scope != PolicyScope.GLOBAL,  # Global first
                p.scope != PolicyScope.REPOSITORY,  # Repo before dir
            ),
        )

        # Evaluate against each policy
        for policy in sorted_policies:
            result = self._evaluate_policy(user, tool_name, tool_arguments, policy)
            if result.action != ActionType.ALLOW:
                # First non-ALLOW result wins (due to sorting)
                return result

        # Default: allow
        return PolicyEvaluationResult(
            action=ActionType.ALLOW,
            severity=Severity.INFO,
            reason="No policy restrictions",
        )

    def _evaluate_policy(
        self,
        user: User,
        tool_name: str,
        tool_arguments: Dict[str, Any],
        policy: Policy,
    ) -> PolicyEvaluationResult:
        """Evaluate a single policy.

        Args:
            user: User
            tool_name: Tool name
            tool_arguments: Tool arguments
            policy: Policy to evaluate

        Returns:
            Evaluation result
        """
        content = policy.content or {}

        # Check firewall rules
        firewall_rules = content.get("firewall", [])
        for rule in firewall_rules:
            if not isinstance(rule, dict):
                continue

            rule_tool = rule.get("tool")
            pattern = rule.get("pattern")
            action = rule.get("action")
            group = rule.get("group")
            severity_str = rule.get("severity", "WARNING")
            message = rule.get("message", "")

            # Check if rule applies to this tool
            if rule_tool and rule_tool != tool_name:
                continue

            # Check group restriction
            if group and group not in (user.groups or []):
                continue

            # Check pattern match (for execute_command tool)
            if pattern and tool_name == "execute_command":
                command = str(tool_arguments.get("command", ""))
                if not re.search(pattern, command):
                    continue

            # Rule matches - return result
            try:
                action_type = ActionType(action)
            except ValueError:
                action_type = ActionType.BLOCK  # Default to block for unknown actions

            try:
                severity = Severity(severity_str)
            except ValueError:
                severity = Severity.WARNING  # Default severity

            return PolicyEvaluationResult(
                action=action_type,
                severity=severity,
                reason=message or f"Policy rule matched: {rule.get('rule_id', 'unknown')}",
                rule_id=rule.get("rule_id"),
                metadata={
                    "policy_id": policy.id,
                    "policy_scope": policy.scope.value,
                    "pattern": pattern,
                },
            )

        # No matching rule - allow
        return PolicyEvaluationResult(
            action=ActionType.ALLOW,
            severity=Severity.INFO,
            reason="No matching firewall rule",
        )

    async def evaluate_global_rules(
        self,
        user: User,
        policies: List[Policy],
    ) -> List[PolicyEvaluationResult]:
        """Evaluate global rules (for context compilation).

        Args:
            user: User
            policies: List of policies

        Returns:
            List of evaluation results
        """
        results = []

        for policy in policies:
            if policy.scope != PolicyScope.GLOBAL:
                continue

            content = policy.content or {}
            global_rules = content.get("global", [])

            for rule in global_rules:
                if not isinstance(rule, dict):
                    continue

                severity_str = rule.get("severity", "INFO")
                instruction = rule.get("instruction", "")

                try:
                    severity = Severity(severity_str)
                except ValueError:
                    severity = Severity.INFO

                results.append(
                    PolicyEvaluationResult(
                        action=ActionType.LOG,  # Global rules are informational
                        severity=severity,
                        reason=instruction,
                        rule_id=rule.get("rule_id"),
                    )
                )

        return results

