"""Tests for policy engine."""

import pytest
from src.core.policy_engine import PolicyEngine, ActionType, Severity
from src.models.policy import Policy, PolicyScope, PolicyPriority
from src.models.user import User


@pytest.fixture
def policy_engine():
    """Create policy engine instance."""
    return PolicyEngine()


@pytest.fixture
def sample_user():
    """Create sample user."""
    user = User()
    user.id = 1
    user.role = "developer"
    user.groups = []
    return user


@pytest.fixture
def block_policy():
    """Create a blocking policy."""
    policy = Policy()
    policy.id = 1
    policy.scope = PolicyScope.GLOBAL
    policy.priority = PolicyPriority.RESTRICTIVE
    policy.content = {
        "firewall": [
            {
                "tool": "execute_command",
                "pattern": "rm -rf",
                "action": "BLOCK",
                "message": "Destructive command blocked",
                "severity": "CRITICAL",
            }
        ]
    }
    return policy


def test_evaluate_tool_call_block(policy_engine, sample_user, block_policy):
    """Test blocking a tool call."""
    result = policy_engine._evaluate_policy(
        sample_user,
        "execute_command",
        {"command": "rm -rf /tmp"},
        block_policy,
    )

    assert result.action == ActionType.BLOCK
    assert result.severity == Severity.CRITICAL


def test_evaluate_tool_call_allow(policy_engine, sample_user, block_policy):
    """Test allowing a tool call that doesn't match."""
    result = policy_engine._evaluate_policy(
        sample_user,
        "execute_command",
        {"command": "ls -la"},
        block_policy,
    )

    assert result.action == ActionType.ALLOW

