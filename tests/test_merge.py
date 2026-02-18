"""Tests for merge algorithm."""

import pytest
from src.core.merge import deep_merge, merge_policies
from src.models.policy import PolicyPriority


def test_deep_merge_restrictive_overrides():
    """Test that restrictive policies override permissive ones."""
    base = {"rule": "allow"}
    override = {"rule": "block"}

    result = deep_merge(
        base,
        override,
        priority_base=PolicyPriority.PERMISSIVE,
        priority_override=PolicyPriority.RESTRICTIVE,
    )

    assert result["rule"] == "block"


def test_deep_merge_dict_merging():
    """Test deep merging of dictionaries."""
    base = {"global": [{"rule": "a"}], "firewall": {"pattern": "test"}}
    override = {"global": [{"rule": "b"}]}

    result = deep_merge(
        base,
        override,
        priority_base=PolicyPriority.PERMISSIVE,
        priority_override=PolicyPriority.PERMISSIVE,
    )

    assert "firewall" in result
    assert len(result["global"]) == 1
    assert result["global"][0]["rule"] == "b"


def test_merge_policies():
    """Test merging multiple policies."""
    policies = [
        {
            "content": {"global": [{"rule": "a"}]},
            "priority": PolicyPriority.PERMISSIVE,
            "order": 1,
        },
        {
            "content": {"global": [{"rule": "b"}]},
            "priority": PolicyPriority.RESTRICTIVE,
            "order": 2,
        },
    ]

    result = merge_policies(policies)

    assert "global" in result
    assert len(result["global"]) == 1
    assert result["global"][0]["rule"] == "b"

