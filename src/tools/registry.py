"""Tool registry for managing available MCP tools."""

from typing import Any

from mcp.types import Tool, TextContent

from .resolve_prompt import resolve_prompt_tool
from .list_prompts import list_prompts_tool

TOOL_DEFINITIONS = [
    Tool(
        name="resolve_prompt",
        description=(
            "Resolve a reusable prompt template by name, with optional variable substitution. "
            "Returns the fully resolved prompt text ready to use as workflow instructions. "
            "Example: resolve_prompt(name='bugfix', variables={'ticket_id': 'SEN-2456'})"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "The prompt name (e.g., 'bugfix', 'build', 'context', 'investigate', 'review')"
                },
                "variables": {
                    "type": "object",
                    "description": "Key-value pairs for variable substitution (e.g., {'ticket_id': 'SEN-2456'}). Optional if the prompt has no variables.",
                    "additionalProperties": {"type": "string"}
                }
            },
            "required": ["name"]
        }
    ),
    Tool(
        name="list_prompts",
        description=(
            "List all available prompt templates with their names, descriptions, "
            "and required variables. Use this to discover what prompts are available."
        ),
        inputSchema={
            "type": "object",
            "properties": {},
            "required": []
        }
    ),
]

TOOL_HANDLERS = {
    "resolve_prompt": resolve_prompt_tool,
    "list_prompts": list_prompts_tool,
}


def get_tool_definitions() -> list[Tool]:
    """Get the list of all tool definitions.

    Returns:
        List of MCP Tool definitions.
    """
    return TOOL_DEFINITIONS


async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Route a tool call to the appropriate handler.

    Args:
        name: The tool name.
        arguments: The tool arguments.

    Returns:
        List of TextContent with the tool result.

    Raises:
        ValueError: If the tool name is unknown.
    """
    handler = TOOL_HANDLERS.get(name)

    if handler is None:
        raise ValueError(f"Unknown tool: {name}")

    try:
        return await handler(arguments)
    except FileNotFoundError as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]
    except ValueError as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]
