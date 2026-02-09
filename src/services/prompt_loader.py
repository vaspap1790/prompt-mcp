"""Service for loading and resolving prompt templates from YAML files."""

import logging
import re
from pathlib import Path
from typing import Optional

import yaml

from src.config import get_settings
from src.models import Prompt, PromptVariable

logger = logging.getLogger(__name__)

# Module-level caches — loaded once on first access
_prompt_cache: Optional[dict[str, Prompt]] = None
_partials_cache: Optional[dict[str, str]] = None


def _parse_variables(vars_list: list[dict]) -> list[PromptVariable]:
    """Parse variable definitions from a YAML variables list.

    Args:
        vars_list: List of variable definition dicts from the YAML file.
            Each dict should have 'name' and optionally 'description'.

    Returns:
        List of PromptVariable instances.
    """
    variables: list[PromptVariable] = []
    for var_def in vars_list:
        name = var_def.get("name", "")
        if not name:
            continue
        description = var_def.get("description", "")
        variables.append(PromptVariable(name=name, description=description))
    return variables


def _load_partials_from_dir(partials_dir: Path) -> dict[str, str]:
    """Load all partials from YAML files in the partials subdirectory.

    Each partial YAML file should have a 'content' key with the reusable text.
    The partial name is read from the 'name' key, falling back to the filename stem.

    Args:
        partials_dir: Path to the partials directory.

    Returns:
        Dictionary mapping partial names to their content strings.
    """
    partials: dict[str, str] = {}

    if not partials_dir.is_dir():
        logger.debug(f"No partials directory found at {partials_dir}")
        return partials

    for yaml_file in sorted(partials_dir.glob("*.yml")):
        try:
            with open(yaml_file, "r") as f:
                data = yaml.safe_load(f)

            if not data or not isinstance(data, dict):
                continue

            partial_name = data.get("name", "") or yaml_file.stem
            content = data.get("content", "")

            if not content:
                logger.debug(f"Skipping partial {yaml_file.name}: no 'content' key")
                continue

            partials[partial_name] = content
            logger.debug(f"Loaded partial '{partial_name}' from {yaml_file.name}")

        except Exception as e:
            logger.warning(f"Could not load partial {yaml_file.name}: {e}")

    logger.info(f"Loaded {len(partials)} partial(s) from {partials_dir}")
    return partials


def _resolve_partials(text: str, partials: dict[str, str]) -> str:
    """Replace {{>partial-name}} includes with partial content.

    Args:
        text: Template text containing {{>partial-name}} includes.
        partials: Dictionary mapping partial names to their content.

    Returns:
        Text with all partial includes resolved.
    """
    def replace_partial(match: re.Match) -> str:
        partial_name = match.group(1)
        content = partials.get(partial_name)
        if content is None:
            logger.warning(f"Partial '{partial_name}' not found, leaving include as-is")
            return match.group(0)
        return content.rstrip("\n")

    return re.sub(r"\{\{>(\S+?)\}\}", replace_partial, text)


def _load_prompts_from_dir(prompts_dir: Path) -> dict[str, Prompt]:
    """Load all prompts from YAML files in the specified directory.

    Each YAML file should have top-level keys: name, description, variables, prompt.
    Falls back to the filename stem if 'name' is missing.

    Args:
        prompts_dir: Path to the directory containing prompt YAML files.

    Returns:
        Dictionary mapping prompt names to Prompt instances.
    """
    prompts: dict[str, Prompt] = {}

    for yaml_file in sorted(prompts_dir.glob("*.yml")):
        try:
            with open(yaml_file, "r") as f:
                data = yaml.safe_load(f)

            if not data or not isinstance(data, dict):
                logger.debug(f"Skipping {yaml_file.name}: empty or non-dict content")
                continue

            # Read prompt name (fall back to filename stem)
            prompt_name = data.get("name", "") or yaml_file.stem
            text = data.get("prompt", "")

            if not text:
                logger.debug(f"Skipping {yaml_file.name}: no 'prompt' key found")
                continue

            description = data.get("description", "")
            vars_list = data.get("variables", [])
            variables = _parse_variables(vars_list) if vars_list else []

            prompts[prompt_name] = Prompt(
                name=prompt_name,
                text=text,
                description=description,
                variables=variables,
                source_file=yaml_file.name,
            )
            logger.debug(f"Loaded prompt '{prompt_name}' from {yaml_file.name}")

        except Exception as e:
            logger.warning(f"Could not load {yaml_file.name}: {e}")

    logger.info(f"Loaded {len(prompts)} prompt(s) from {prompts_dir}")
    return prompts


def _get_partials() -> dict[str, str]:
    """Get the partials cache, loading from disk on first access.

    Returns:
        Dictionary mapping partial names to their content strings.
    """
    global _partials_cache
    if _partials_cache is None:
        settings = get_settings()
        partials_dir = settings.prompts_dir / "partials"
        _partials_cache = _load_partials_from_dir(partials_dir)
    return _partials_cache


def _get_cache() -> dict[str, Prompt]:
    """Get the prompt cache, loading from disk on first access.

    Returns:
        Dictionary mapping prompt names to Prompt instances.
    """
    global _prompt_cache
    if _prompt_cache is None:
        settings = get_settings()
        _prompt_cache = _load_prompts_from_dir(settings.prompts_dir)
    return _prompt_cache


def _substitute_variables(text: str, variables: dict[str, str]) -> str:
    """Replace {{variable}} placeholders with actual values.

    Args:
        text: Template text containing {{variable_name}} placeholders.
        variables: Key-value pairs for substitution.

    Returns:
        Text with placeholders replaced by their values.
    """
    def replace_var(match: re.Match) -> str:
        var_name = match.group(1)
        return variables.get(var_name, match.group(0))

    return re.sub(r"\{\{(\w+)\}\}", replace_var, text)


def load_all_prompts() -> dict[str, Prompt]:
    """Load all available prompts.

    Returns:
        Dictionary mapping prompt names to Prompt instances.
    """
    return _get_cache()


def load_prompt(name: str) -> Prompt:
    """Load a single prompt by name.

    Args:
        name: The prompt name (e.g., 'bugfix', 'review').

    Returns:
        The Prompt instance.

    Raises:
        FileNotFoundError: If no prompt with the given name exists.
    """
    prompts = _get_cache()
    prompt = prompts.get(name)

    if prompt is None:
        available = ", ".join(sorted(prompts.keys())) or "(none)"
        raise FileNotFoundError(
            f"Prompt '{name}' not found. Available prompts: {available}"
        )

    return prompt


def resolve_prompt(name: str, variables: Optional[dict[str, str]] = None) -> str:
    """Resolve a prompt template by name with variable substitution.

    Args:
        name: The prompt name (e.g., 'bugfix').
        variables: Optional key-value pairs for variable substitution.

    Returns:
        The fully resolved prompt text.

    Raises:
        FileNotFoundError: If no prompt with the given name exists.
        ValueError: If required variables are missing.
    """
    prompt = load_prompt(name)
    variables = variables or {}

    # Check for missing required variables
    required = prompt.required_variable_names
    if required:
        missing = [v for v in required if v not in variables]
        if missing:
            raise ValueError(
                f"Missing required variable(s) for prompt '{name}': {', '.join(missing)}. "
                f"Required: {', '.join(required)}"
            )

    # Two-pass resolution: partials first, then variables
    partials = _get_partials()
    resolved = _resolve_partials(prompt.text, partials)
    resolved = _substitute_variables(resolved, variables)
    return resolved
