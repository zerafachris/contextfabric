"""Authentication middleware for MCP server."""

from typing import Optional, Any
from mcp.server import Server

from src.services.auth_service import AuthService


async def authenticate_client(
    server: Server,
    initialization_options: Any,
) -> Optional[int]:
    """Authenticate MCP client and return user ID.

    Args:
        server: MCP server instance
        client_info: Client information
        initialization_options: Initialization options from client

    Returns:
        User ID if authenticated, None otherwise
    """
    auth_service = AuthService()

    # Extract API key from initialization options
    # In Phase 1, we use simple API key auth
    api_key = None
    if hasattr(initialization_options, "api_key"):
        api_key = initialization_options.api_key
    elif isinstance(initialization_options, dict):
        api_key = initialization_options.get("api_key")

    if not api_key:
        return None

    user = await auth_service.authenticate_api_key(api_key)
    return user.id if user else None

