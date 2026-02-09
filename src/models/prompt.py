"""Prompt data models."""

from dataclasses import dataclass, field


@dataclass
class PromptVariable:
    """Represents a variable in a prompt template.

    Attributes:
        name: Variable name used in {{name}} placeholders.
        description: Human-readable description of the variable.
    """

    name: str
    description: str = ""

    def to_dict(self) -> dict:
        """Convert to a plain dictionary.

        Returns:
            Dictionary with name and description keys.
        """
        return {
            "name": self.name,
            "description": self.description,
        }


@dataclass
class Prompt:
    """Represents a loaded prompt template.

    Attributes:
        name: Prompt name (e.g., 'bugfix').
        description: Human-readable description for discovery via list_prompts.
        text: Raw template text with {{variable}} placeholders.
        variables: List of variable definitions.
        source_file: Name of the YAML file this was loaded from.
    """

    name: str
    text: str
    description: str = ""
    variables: list[PromptVariable] = field(default_factory=list)
    source_file: str = ""

    @property
    def required_variable_names(self) -> list[str]:
        """Get list of required variable names.

        Returns:
            List of variable name strings.
        """
        return [v.name for v in self.variables]

    def to_dict(self) -> dict:
        """Convert to a plain dictionary.

        Returns:
            Dictionary with name, variables, and source_file keys.
        """
        return {
            "name": self.name,
            "description": self.description,
            "variables": [v.to_dict() for v in self.variables],
            "source_file": self.source_file,
        }
