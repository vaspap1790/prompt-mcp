"""JSON serialization utilities."""

import json
from typing import Any


def to_json(data: Any, indent: int = 2) -> str:
    """Serialize data to a JSON string.

    Args:
        data: The data to serialize.
        indent: Number of spaces for indentation.

    Returns:
        A formatted JSON string.
    """
    return json.dumps(data, indent=indent, ensure_ascii=False)
