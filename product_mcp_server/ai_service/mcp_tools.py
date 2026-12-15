from pathlib import Path

from fastmcp import Client
from fastmcp.exceptions import ToolError

# Absolute path to the MCP server, so this works from any folder
SERVER_PATH = Path(__file__).resolve().parent.parent / "server" / "server.py"


def create_client():
    """Create an MCP client that starts our MCP server and talks to it."""
    return Client(SERVER_PATH)


async def get_tools_for_claude(client):
    """List the MCP server's tools in the format the Anthropic API expects.

    Each tool's name, docstring and input types come straight from server.py,
    so Claude sees exactly the tools we defined, nothing more.
    """
    tools = await client.list_tools()
    return [
        {
            "name": tool.name,
            "description": tool.description or "",
            "input_schema": tool.input_schema,
        }
        for tool in tools
    ]


async def call_tool(client, name, arguments):
    """Call one MCP tool and return its result as a dict.

    If the call itself fails (e.g. bad arguments), return an error dict
    instead of crashing, so the agent can still explain what went wrong.
    """
    try:
        result = await client.call_tool(name, arguments)
    except ToolError as error:
        return {"error": "tool_error", "message": str(error)}
    return result.data
