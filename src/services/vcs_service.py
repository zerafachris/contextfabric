"""VCS integration service for GitHub and GitLab."""

from typing import Optional, List
from github import Github
from gitlab import Gitlab
from sqlalchemy.orm import Session

from src.models.repository import Repository, VCSType
from src.config.database import get_db_context
from src.config.settings import settings


class VCSService:
    """Service for interacting with version control systems."""

    def __init__(self):
        """Initialize VCS clients."""
        self.github_client: Optional[Github] = None
        self.gitlab_client: Optional[Gitlab] = None

        if settings.github_token:
            self.github_client = Github(settings.github_token)

        if settings.gitlab_token:
            self.gitlab_client = Gitlab(
                url="https://gitlab.com",
                private_token=settings.gitlab_token,
            )

    async def list_connected_repositories(self) -> List[Repository]:
        """List all connected repositories.

        Returns:
            List of repository models
        """
        with get_db_context() as db:
            repos = db.query(Repository).all()
            return repos

    async def read_file(self, repo_path: str, file_path: str) -> str:
        """Read a file from a repository.

        Args:
            repo_path: Repository path (e.g., "owner/repo")
            file_path: Path to file within repository

        Returns:
            File contents
        """
        # Determine VCS type and read file
        with get_db_context() as db:
            repo = db.query(Repository).filter(
                Repository.repo_path == repo_path,
            ).first()

            if not repo:
                raise ValueError(f"Repository not found: {repo_path}")

            if repo.vcs_type == VCSType.GITHUB:
                return await self._read_github_file(repo_path, file_path)
            elif repo.vcs_type == VCSType.GITLAB:
                return await self._read_gitlab_file(repo_path, file_path)
            else:
                raise ValueError(f"Unsupported VCS type: {repo.vcs_type}")

    async def _read_github_file(self, repo_path: str, file_path: str) -> str:
        """Read file from GitHub.

        Args:
            repo_path: Repository path
            file_path: File path

        Returns:
            File contents
        """
        if not self.github_client:
            raise ValueError("GitHub client not initialized")

        repo = self.github_client.get_repo(repo_path)
        file = repo.get_contents(file_path)
        return file.decoded_content.decode("utf-8")

    async def _read_gitlab_file(self, repo_path: str, file_path: str) -> str:
        """Read file from GitLab.

        Args:
            repo_path: Repository path
            file_path: File path

        Returns:
            File contents
        """
        if not self.gitlab_client:
            raise ValueError("GitLab client not initialized")

        project = self.gitlab_client.projects.get(repo_path)
        file = project.files.get(file_path, ref="main")
        return file.decode().decode("utf-8")

    async def discover_agents_md_files(self, repo_path: str) -> List[str]:
        """Discover all AGENTS.md files in a repository.

        Args:
            repo_path: Repository path

        Returns:
            List of paths to AGENTS.md files
        """
        # This would recursively search for AGENTS.md files
        # For now, return common locations
        common_paths = [
            "AGENTS.md",
            ".cursor/AGENTS.md",
            "docs/AGENTS.md",
        ]

        found_paths = []
        for path in common_paths:
            try:
                await self.read_file(repo_path, path)
                found_paths.append(path)
            except Exception:
                continue

        return found_paths

