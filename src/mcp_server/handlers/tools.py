"""MCP tool handlers."""

from typing import Any
from typing import Any
from mcp.types import Tool, TextContent
from mcp.server import Server

from src.core.audit import AuditService
from src.core.firewall import FirewallService


async def list_tools(server: Server) -> list[Tool]:
    """List available tools.

    Args:
        server: MCP server instance

    Returns:
        List of available tools
    """
    # For Phase 1, we provide passthrough tools
    # In Phase 3, these will be intercepted by the firewall
    tools = [
        Tool(
            name="execute_command",
            description="Execute a shell command",
            inputSchema={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The command to execute",
                    },
                    "working_directory": {
                        "type": "string",
                        "description": "Working directory for the command",
                    },
                },
                "required": ["command"],
            },
        ),
        Tool(
            name="read_file",
            description="Read a file from the repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file",
                    },
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="write_file",
            description="Write content to a file",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file",
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write",
                    },
                },
                "required": ["path", "content"],
            },
        ),
    ]

    return tools


async def call_tool(
    server: Server,
    name: str,
    arguments: dict[str, Any] | None,
) -> list[TextContent]:
    """Call a tool (with firewall interception in Phase 3).

    Args:
        server: MCP server instance
        name: Tool name
        arguments: Tool arguments

    Returns:
        Tool execution results
    """
    audit_service = AuditService()
    firewall_service = FirewallService()

    # Get user from server context
    user_id = getattr(server, "_user_id", None)
    repo_id = getattr(server, "_repo_id", None)

    # Phase 3: Firewall interception
    # For Phase 1, this is passthrough
    if firewall_service.is_enabled():
        decision = await firewall_service.evaluate_tool_call(
            user_id=user_id,
            tool_name=name,
            tool_arguments=arguments or {},
        )

        if decision.action == "BLOCK":
            # Log blocked attempt
            await audit_service.log_tool_call(
                user_id=user_id,
                repository_id=repo_id,
                tool_name=name,
                tool_call=arguments,
                result={"blocked": True, "reason": decision.reason},
            )
            return [
                TextContent(
                    type="text",
                    text=f"Tool call blocked: {decision.reason}",
                )
            ]

        if decision.action == "REQUIRE_APPROVAL":
            # Create approval request
            approval_id = await firewall_service.request_approval(
                user_id=user_id,
                repository_id=repo_id,
                tool_name=name,
                tool_arguments=arguments or {},
                reason=decision.reason,
            )
            return [
                TextContent(
                    type="text",
                    text=f"Approval required. Request ID: {approval_id}. Please wait for approval.",
                )
            ]

    # Execute tool (passthrough for Phase 1)
    # In a real implementation, this would execute the actual tool
    result = f"Tool '{name}' executed with arguments: {arguments}"

    # Log tool call
    await audit_service.log_tool_call(
        user_id=user_id,
        repository_id=repo_id,
        tool_name=name,
        tool_call=arguments,
        result={"success": True, "output": result},
    )

    return [TextContent(type="text", text=result)]

