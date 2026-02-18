"""Deep merge algorithm for policy resolution."""

from typing import Dict, Any, List
from enum import Enum

from src.models.policy import PolicyPriority


class MergeStrategy(str, Enum):
    """Merge strategy types."""

    RESTRICTIVE_OVERRIDES = "restrictive_overrides"  # Restrictive always wins
    DEEP_MERGE = "deep_merge"  # Deep merge dictionaries
    APPEND = "append"  # Append to lists
    REPLACE = "replace"  # Replace entirely


def deep_merge(
    base: Dict[str, Any],
    override: Dict[str, Any],
    priority_base: PolicyPriority = PolicyPriority.PERMISSIVE,
    priority_override: PolicyPriority = PolicyPriority.PERMISSIVE,
) -> Dict[str, Any]:
    """Deep merge two policy dictionaries.

    The merge follows these rules:
    - Restrictive policies always override permissive ones
    - If priorities are equal, override takes precedence
    - Lists are merged (appended)
    - Dictionaries are recursively merged

    Args:
        base: Base policy dictionary
        override: Override policy dictionary
        priority_base: Priority of base policy
        priority_override: Priority of override policy

    Returns:
        Merged policy dictionary
    """
    # Determine which policy should take precedence
    if priority_override == PolicyPriority.RESTRICTIVE:
        if priority_base == PolicyPriority.PERMISSIVE:
            # Restrictive always wins over permissive
            return _merge_dicts(override, base, MergeStrategy.RESTRICTIVE_OVERRIDES)
    elif priority_base == PolicyPriority.RESTRICTIVE:
        if priority_override == PolicyPriority.PERMISSIVE:
            # Base is restrictive, override is permissive - base wins
            return _merge_dicts(base, override, MergeStrategy.RESTRICTIVE_OVERRIDES)

    # Same priority or both permissive - override takes precedence
    return _merge_dicts(base, override, MergeStrategy.DEEP_MERGE)


def _merge_dicts(
    base: Dict[str, Any],
    override: Dict[str, Any],
    strategy: MergeStrategy,
) -> Dict[str, Any]:
    """Merge two dictionaries according to strategy.

    Args:
        base: Base dictionary
        override: Override dictionary
        strategy: Merge strategy

    Returns:
        Merged dictionary
    """
    result = base.copy()

    for key, value in override.items():
        if key not in result:
            # New key, just add it
            result[key] = value
        elif isinstance(result[key], dict) and isinstance(value, dict):
            # Both are dicts, recursively merge
            result[key] = _merge_dicts(result[key], value, strategy)
        elif isinstance(result[key], list) and isinstance(value, list):
            # Both are lists, merge them
            if strategy == MergeStrategy.APPEND:
                result[key] = result[key] + value
            else:
                result[key] = value  # Replace
        else:
            # Override takes precedence
            result[key] = value

    return result


def merge_policies(policies: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge multiple policies into a single policy.

    Policies are merged in order, with restrictive policies
    always overriding permissive ones.

    Args:
        policies: List of policy dictionaries with 'content' and 'priority' keys

    Returns:
        Merged policy dictionary
    """
    if not policies:
        return {}

    # Sort policies: restrictive first, then by order
    sorted_policies = sorted(
        policies,
        key=lambda p: (
            p.get("priority") != PolicyPriority.RESTRICTIVE,
            p.get("order", 0),
        ),
    )

    result = {}
    for policy in sorted_policies:
        content = policy.get("content", {})
        priority = policy.get("priority", PolicyPriority.PERMISSIVE)

        result = deep_merge(
            result,
            content,
            priority_base=PolicyPriority.PERMISSIVE,  # Result is always permissive initially
            priority_override=priority,
        )

    return result

