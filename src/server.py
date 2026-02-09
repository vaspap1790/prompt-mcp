"""MCP server implementation.

Exposes prompt templates through two MCP capabilities:

- **Tools** — ``resolve_prompt`` and ``list_prompts`` for clients that consume
  MCP Tools.
- **Prompts** — ``prompts/list`` and ``prompts/get`` for clients that consume
  MCP Prompts (the spec-standard way to surface user-controlled templates).

Both interfaces delegate to the same :mod:`src.services.prompt_loader` so they
always return identical results.
"""

import logging
from typing import Any

from mcp.server import Server
from mcp.types import (
    GetPromptResult,
    Prompt as MCPPrompt,
    PromptArgument,
    PromptMessage,
    TextContent,
    Tool,
)

from src.services.prompt_loader import load_all_prompts, resolve_prompt
from src.tools import get_tool_definitions, call_tool

logger = logging.getLogger(__name__)


def create_server() -> Server:
    """Create and configure the MCP server.

    Returns:
        A configured MCP Server instance with tool and prompt handlers
        registered.
    """
    app = Server("prompt-mcp-server")

    # -- Tools capability (resolve_prompt, list_prompts) ---------------------

    @app.list_tools()
    async def list_tools() -> list[Tool]:
        return get_tool_definitions()

    @app.call_tool()
    async def handle_call_tool(name: str, arguments: Any) -> list[TextContent]:
        logger.info(f"Tool called: {name} with arguments: {arguments}")
        return await call_tool(name, arguments)

    # -- Prompts capability (prompts/list, prompts/get) ----------------------

    @app.list_prompts()
    async def handle_list_prompts() -> list[MCPPrompt]:
        """Return all available prompt templates with their arguments."""
        prompts = load_all_prompts()
        return [
            MCPPrompt(
                name=p.name,
                description=p.description or None,
                arguments=[
                    PromptArgument(
                        name=v.name,
                        description=v.description or None,
                        required=True,
                    )
                    for v in p.variables
                ] or None,
            )
            for p in prompts.values()
        ]

    @app.get_prompt()
    async def handle_get_prompt(
        name: str, arguments: dict[str, str] | None
    ) -> GetPromptResult:
        """Resolve a prompt by name with optional variable substitution.

        Partials are expanded first, then variables are substituted.
        """
        logger.info(f"Prompt requested: {name} with arguments: {arguments}")
        resolved_text = resolve_prompt(name, arguments or {})
        return GetPromptResult(
            description=f"Resolved prompt: {name}",
            messages=[
                PromptMessage(
                    role="user",
                    content=TextContent(type="text", text=resolved_text),
                )
            ],
        )

    return app
