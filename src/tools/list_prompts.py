"""Tool for listing all available prompts."""

import logging

from mcp.types import TextContent

from src.services import load_all_prompts
from src.utils import to_json

logger = logging.getLogger(__name__)


async def list_prompts_tool(arguments: dict) -> list[TextContent]:
    """List all available prompts with their variables.

    Args:
        arguments: Empty dict (no arguments needed).

    Returns:
        JSON array of prompt summaries as a list of TextContent.
    """
    prompts = load_all_prompts()

    result = [prompt.to_dict() for prompt in prompts.values()]

    logger.info(f"Listed {len(result)} available prompts")
    return [TextContent(type="text", text=to_json(result))]
