"""Error handling utilities."""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def validate_required_argument(arguments: dict, arg_name: str) -> Optional[str]:
    """Validate that a required argument is present and non-empty.

    Args:
        arguments: Dictionary of tool arguments.
        arg_name: Name of the required argument.

    Returns:
        The argument value if present and non-empty, otherwise None.
    """
    value = arguments.get(arg_name)
    if not value:
        logger.warning(f"Missing required argument: {arg_name}")
    return value
