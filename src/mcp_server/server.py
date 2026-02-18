"""Main MCP server implementation."""

import asyncio
import sys
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Resource, Tool

from src.config.settings import settings
from src.mcp_server.handlers.resources import list_resources, read_resource
from src.mcp_server.handlers.tools import list_tools, call_tool


# Create MCP server instance
app = Server("contextfabric")


@app.list_resources()
async def handle_list_resources() -> list[Resource]:
    """Handle list_resources request."""
    return await list_resources(app)


@app.read_resource()
async def handle_read_resource(uri: str) -> str:
    """Handle read_resource request."""
    return await read_resource(app, uri)


@app.list_tools()
async def handle_list_tools() -> list[Tool]:
    """Handle list_tools request."""
    return await list_tools(app)


@app.call_tool()
async def handle_call_tool(name: str, arguments: dict | None) -> list:
    """Handle call_tool request."""
    return await call_tool(app, name, arguments)


async def main():
    """Main entry point for MCP server."""
    # Run server over stdio (for IDE integration)
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


if __name__ == "__main__":
    asyncio.run(main())

