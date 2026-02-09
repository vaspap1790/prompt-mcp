"""Tool for resolving a prompt template by name."""

import logging

from mcp.types import TextContent

from src.services import resolve_prompt
from src.utils import validate_required_argument

logger = logging.getLogger(__name__)


async def resolve_prompt_tool(arguments: dict) -> list[TextContent]:
    """Resolve a prompt by name with variable substitution.

    Args:
        arguments: Dict containing 'name' (required) and 'variables' (optional).

    Returns:
        The fully resolved prompt text as a list of TextContent.
    """
    name = validate_required_argument(arguments, "name")
    if not name:
        return [TextContent(type="text", text="Error: 'name' is required")]

    variables = arguments.get("variables", {})

    resolved_text = resolve_prompt(name, variables)

    logger.info(f"Successfully resolved prompt '{name}'")
    return [TextContent(type="text", text=resolved_text)]
