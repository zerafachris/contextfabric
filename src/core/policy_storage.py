"""Policy storage and versioning service with conflict detection."""

from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_

from src.models.policy import Policy, PolicyScope, PolicyPriority
from src.models.repository import Repository
from src.config.database import get_db_context
from src.core.merge import merge_policies


class PolicyConflict:
    """Represents a policy conflict."""

    def __init__(
        self,
        policy1: Policy,
        policy2: Policy,
        conflict_type: str,
        description: str,
    ):
        """Initialize policy conflict.

        Args:
            policy1: First conflicting policy
            policy2: Second conflicting policy
            conflict_type: Type of conflict
            description: Description of the conflict
        """
        self.policy1 = policy1
        self.policy2 = policy2
        self.conflict_type = conflict_type
        self.description = description


class PolicyStorageService:
    """Service for policy storage, versioning, and conflict detection."""

    def create_policy(
        self,
        scope: PolicyScope,
        content: Dict[str, Any],
        priority: PolicyPriority = PolicyPriority.PERMISSIVE,
        repository_id: Optional[int] = None,
        directory_path: Optional[str] = None,
        created_by: Optional[int] = None,
    ) -> Policy:
        """Create a new policy.

        Args:
            scope: Policy scope
            content: Policy content (JSON)
            priority: Policy priority
            repository_id: Repository ID (for repo/directory scopes)
            directory_path: Directory path (for directory scope)
            created_by: User ID who created the policy

        Returns:
            Created policy
        """
        with get_db_context() as db:
            policy = Policy(
                scope=scope,
                content=content,
                priority=priority,
                repository_id=repository_id,
                directory_path=directory_path,
                created_by=created_by,
                version=1,
                is_active=True,
            )
            db.add(policy)
            db.commit()
            db.refresh(policy)
            return policy

    def update_policy(
        self,
        policy_id: int,
        content: Dict[str, Any],
        priority: Optional[PolicyPriority] = None,
    ) -> Policy:
        """Update a policy (creates new version).

        Args:
            policy_id: Policy ID
            content: New policy content
            priority: New priority (optional)

        Returns:
            Updated policy
        """
        with get_db_context() as db:
            old_policy = db.query(Policy).filter(Policy.id == policy_id).first()
            if not old_policy:
                raise ValueError(f"Policy not found: {policy_id}")

            # Create new version
            new_policy = Policy(
                scope=old_policy.scope,
                content=content,
                priority=priority or old_policy.priority,
                repository_id=old_policy.repository_id,
                directory_path=old_policy.directory_path,
                created_by=old_policy.created_by,
                version=old_policy.version + 1,
                is_active=True,
            )

            # Deactivate old policy
            old_policy.is_active = False

            db.add(new_policy)
            db.commit()
            db.refresh(new_policy)
            return new_policy

    def detect_conflicts(
        self,
        repository_id: Optional[int] = None,
        directory_path: Optional[str] = None,
    ) -> List[PolicyConflict]:
        """Detect policy conflicts.

        Args:
            repository_id: Repository ID to check (optional)
            directory_path: Directory path to check (optional)

        Returns:
            List of detected conflicts
        """
        conflicts = []

        with get_db_context() as db:
            # Get all active policies for the scope
            query = db.query(Policy).filter(Policy.is_active == True)

            if repository_id:
                query = query.filter(
                    and_(
                        Policy.repository_id == repository_id,
                        Policy.scope.in_([PolicyScope.REPOSITORY, PolicyScope.DIRECTORY]),
                    )
                )
            else:
                query = query.filter(Policy.scope == PolicyScope.GLOBAL)

            if directory_path:
                query = query.filter(Policy.directory_path == directory_path)

            policies = query.all()

            # Check for conflicts between policies
            for i, policy1 in enumerate(policies):
                for policy2 in policies[i + 1:]:
                    conflict = self._check_policy_conflict(policy1, policy2)
                    if conflict:
                        conflicts.append(conflict)

        return conflicts

    def _check_policy_conflict(
        self,
        policy1: Policy,
        policy2: Policy,
    ) -> Optional[PolicyConflict]:
        """Check if two policies conflict.

        Args:
            policy1: First policy
            policy2: Second policy

        Returns:
            PolicyConflict if conflict exists, None otherwise
        """
        # Check for conflicting rules
        content1 = policy1.content or {}
        content2 = policy2.content or {}

        # Check firewall rules for conflicts
        firewall1 = content1.get("firewall", [])
        firewall2 = content2.get("firewall", [])

        for rule1 in firewall1:
            if not isinstance(rule1, dict):
                continue

            tool1 = rule1.get("tool")
            pattern1 = rule1.get("pattern")

            for rule2 in firewall2:
                if not isinstance(rule2, dict):
                    continue

                tool2 = rule2.get("tool")
                pattern2 = rule2.get("pattern")

                # Check for same tool with conflicting actions
                if tool1 == tool2 and pattern1 == pattern2:
                    action1 = rule1.get("action")
                    action2 = rule2.get("action")

                    if action1 != action2:
                        return PolicyConflict(
                            policy1=policy1,
                            policy2=policy2,
                            conflict_type="firewall_action_conflict",
                            description=f"Conflicting actions for tool {tool1}: {action1} vs {action2}",
                        )

        # Check for priority conflicts (restrictive vs permissive on same scope)
        if policy1.scope == policy2.scope:
            if policy1.priority != policy2.priority:
                return PolicyConflict(
                    policy1=policy1,
                    policy2=policy2,
                    conflict_type="priority_conflict",
                    description=f"Conflicting priorities: {policy1.priority} vs {policy2.priority}",
                )

        return None

    def get_policy_history(self, policy_id: int) -> List[Policy]:
        """Get version history for a policy.

        Args:
            policy_id: Policy ID

        Returns:
            List of policy versions (oldest first)
        """
        with get_db_context() as db:
            # Get all versions of this policy (by scope, repo, directory)
            policy = db.query(Policy).filter(Policy.id == policy_id).first()
            if not policy:
                return []

            query = db.query(Policy).filter(
                Policy.scope == policy.scope,
                Policy.repository_id == policy.repository_id,
                Policy.directory_path == policy.directory_path,
            ).order_by(Policy.version.asc())

            return query.all()

