"""Context compiler for resolving and merging context from multiple sources."""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from src.models.policy import Policy, PolicyScope, PolicyPriority
from src.models.repository import Repository
from src.models.user import User
from src.core.merge import merge_policies
from src.config.database import get_db_context
from src.services.vcs_service import VCSService
from src.core.rbac import RBACService


class ContextCompiler:
    """Service for compiling context from multiple sources."""

    def __init__(self):
        """Initialize context compiler."""
        self.vcs_service = VCSService()
        self.rbac_service = RBACService()

    async def compile_context(
        self,
        user_id: int,
        repository_path: str,
        directory_path: Optional[str] = None,
    ) -> str:
        """Compile context for a user in a specific repository/directory.

        Args:
            user_id: User ID
            repository_path: Repository path (e.g., "owner/repo")
            directory_path: Optional directory path within repository

        Returns:
            Compiled context as markdown string
        """
        with get_db_context() as db:
            # Get user
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError(f"User not found: {user_id}")

            # Get repository
            repo = db.query(Repository).filter(
                Repository.repo_path == repository_path,
            ).first()
            if not repo:
                raise ValueError(f"Repository not found: {repository_path}")

            # Collect policies from all scopes
            policies = []

            # 1. Global policies
            global_policies = db.query(Policy).filter(
                Policy.scope == PolicyScope.GLOBAL,
                Policy.is_active == True,
            ).all()

            for policy in global_policies:
                policies.append({
                    "content": policy.content,
                    "priority": policy.priority,
                    "order": 1,
                })

            # 2. Repository policies
            repo_policies = db.query(Policy).filter(
                Policy.scope == PolicyScope.REPOSITORY,
                Policy.repository_id == repo.id,
                Policy.is_active == True,
            ).all()

            for policy in repo_policies:
                policies.append({
                    "content": policy.content,
                    "priority": policy.priority,
                    "order": 2,
                })

            # 3. Directory policies (if directory_path provided)
            if directory_path:
                dir_policies = db.query(Policy).filter(
                    Policy.scope == PolicyScope.DIRECTORY,
                    Policy.repository_id == repo.id,
                    Policy.directory_path == directory_path,
                    Policy.is_active == True,
                ).all()

                for policy in dir_policies:
                    policies.append({
                        "content": policy.content,
                        "priority": policy.priority,
                        "order": 3,
                    })

            # 4. Read AGENTS.md files from repository
            agents_md_content = await self._read_agents_md_files(repo)

            # Merge all policies
            merged_policy = merge_policies(policies)

            # Apply RBAC filtering
            filtered_context = await self.rbac_service.apply_context_masking(
                user=user,
                context=merged_policy,
                repository=repo,
            )

            # Compile into markdown
            markdown = self._compile_to_markdown(filtered_context, agents_md_content)

            return markdown

    async def _read_agents_md_files(self, repo: Repository) -> Dict[str, str]:
        """Read all AGENTS.md files from a repository.

        Args:
            repo: Repository model

        Returns:
            Dictionary mapping file paths to content
        """
        content_map = {}
        for path in repo.agents_md_paths or []:
            try:
                content = await self.vcs_service.read_file(repo.repo_path, path)
                content_map[path] = content
            except Exception:
                # File might not exist or be inaccessible
                continue

        return content_map

    def _compile_to_markdown(
        self,
        policy: Dict[str, Any],
        agents_md_content: Dict[str, str],
    ) -> str:
        """Compile policy and AGENTS.md content into markdown.

        Args:
            policy: Merged policy dictionary
            agents_md_content: Dictionary of AGENTS.md file contents

        Returns:
            Compiled markdown string
        """
        sections = []

        # Add global instructions from policy
        if "global" in policy:
            sections.append("# Global Policy\n")
            for rule in policy["global"]:
                if isinstance(rule, dict):
                    instruction = rule.get("instruction", "")
                    severity = rule.get("severity", "")
                    if instruction:
                        sections.append(f"- **{severity}**: {instruction}\n")

        # Add firewall rules (for reference, not enforcement here)
        if "firewall" in policy:
            sections.append("\n## Firewall Rules\n")
            for rule in policy["firewall"]:
                if isinstance(rule, dict):
                    tool = rule.get("tool", "")
                    action = rule.get("action", "")
                    message = rule.get("message", "")
                    sections.append(f"- **{tool}** ({action}): {message}\n")

        # Add AGENTS.md content
        if agents_md_content:
            sections.append("\n## Repository Context\n")
            for path, content in agents_md_content.items():
                sections.append(f"### {path}\n\n{content}\n\n")

        return "\n".join(sections)

