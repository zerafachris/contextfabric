"""MCP resource handlers."""

from typing import Optional
from mcp.types import Resource
from mcp.server import Server

from src.services.vcs_service import VCSService
from src.core.audit import AuditService


async def list_resources(
    server: Server,
    uri: Optional[str] = None,
) -> list[Resource]:
    """List available resources (context files).

    Args:
        server: MCP server instance
        uri: Optional URI filter

    Returns:
        List of available resources
    """
    vcs_service = VCSService()

    # For Phase 1, return AGENTS.md files from connected repositories
    resources = []
    repos = await vcs_service.list_connected_repositories()

    for repo in repos:
        for agents_md_path in repo.agents_md_paths or []:
            resource_uri = f"contextfabric://{repo.repo_path}/{agents_md_path}"
            resources.append(
                Resource(
                    uri=resource_uri,
                    name=f"{repo.repo_path}/{agents_md_path}",
                    description=f"Agent context from {repo.repo_path}",
                    mimeType="text/markdown",
                )
            )

    return resources


async def read_resource(
    server: Server,
    uri: str,
) -> str:
    """Read a resource (context file).

    Args:
        server: MCP server instance
        uri: Resource URI

    Returns:
        Resource content
    """
    vcs_service = VCSService()
    audit_service = AuditService()

    # Parse URI: contextfabric://repo_path/file_path
    if not uri.startswith("contextfabric://"):
        raise ValueError(f"Invalid resource URI: {uri}")

    path = uri.replace("contextfabric://", "")
    parts = path.split("/", 1)
    if len(parts) != 2:
        raise ValueError(f"Invalid resource URI format: {uri}")

    repo_path, file_path = parts

    # Get user from server context (set during authentication)
    user_id = getattr(server, "_user_id", None)

    # Read file from VCS
    content = await vcs_service.read_file(repo_path, file_path)

    # Log context request
    if user_id:
        await audit_service.log_context_request(
            user_id=user_id,
            repository_path=repo_path,
            file_path=file_path,
            content_length=len(content),
        )

    return content

