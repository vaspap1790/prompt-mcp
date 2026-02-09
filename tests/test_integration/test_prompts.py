"""Integration tests for prompt loading and resolution.

These tests require PROMPTS_DIR to be set and pointing to a valid directory
containing prompt YAML files (bugfix, build, context, investigate, review).
"""

import pytest

from src.services.prompt_loader import (
    load_all_prompts,
    load_prompt,
    resolve_prompt,
    _prompt_cache,
)
import src.services.prompt_loader as prompt_loader_module


@pytest.fixture(autouse=True)
def clear_cache():
    """Clear the prompt and partials caches before each test to ensure a fresh load."""
    prompt_loader_module._prompt_cache = None
    prompt_loader_module._partials_cache = None
    yield
    prompt_loader_module._prompt_cache = None
    prompt_loader_module._partials_cache = None


@pytest.mark.integration
class TestLoadAllPrompts:
    """Tests for loading all prompts from disk."""

    def test_load_all_prompts_returns_dict(self, settings):
        """All prompts load without errors and return a non-empty dict."""
        prompts = load_all_prompts()
        assert isinstance(prompts, dict)
        assert len(prompts) > 0

    def test_load_all_prompts_contains_expected_names(self, settings):
        """The expected prompt names are present."""
        prompts = load_all_prompts()
        expected_names = {"bugfix", "build", "context", "investigate", "review"}
        actual_names = set(prompts.keys())
        for name in expected_names:
            assert name in actual_names, f"Expected prompt '{name}' not found. Got: {actual_names}"

    def test_each_prompt_has_text(self, settings):
        """Every loaded prompt has non-empty template text."""
        prompts = load_all_prompts()
        for name, prompt in prompts.items():
            assert prompt.text, f"Prompt '{name}' has empty text"

    def test_each_prompt_has_source_file(self, settings):
        """Every loaded prompt records its source YAML file."""
        prompts = load_all_prompts()
        for name, prompt in prompts.items():
            assert prompt.source_file, f"Prompt '{name}' has empty source_file"
            assert prompt.source_file.endswith(".yml"), (
                f"Prompt '{name}' source_file should end with .yml, got: {prompt.source_file}"
            )


@pytest.mark.integration
class TestLoadPrompt:
    """Tests for loading a single prompt by name."""

    def test_load_existing_prompt(self, settings):
        """Loading a known prompt returns the correct Prompt object."""
        prompt = load_prompt("bugfix")
        assert prompt.name == "bugfix"
        assert len(prompt.text) > 0

    def test_load_nonexistent_prompt_raises(self, settings):
        """Loading a non-existent prompt raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError, match="not found"):
            load_prompt("this_prompt_does_not_exist")


@pytest.mark.integration
class TestResolvePrompt:
    """Tests for resolving prompts with variable substitution."""

    def test_resolve_bugfix_with_ticket_id(self, settings):
        """Resolving 'bugfix' with a ticket_id substitutes correctly."""
        result = resolve_prompt("bugfix", {"ticket_id": "TEST-123"})
        assert "TEST-123" in result
        assert "{{ticket_id}}" not in result

    def test_resolve_review_no_variables(self, settings):
        """Resolving 'review' (no variables) returns non-empty text."""
        result = resolve_prompt("review")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_resolve_nonexistent_prompt_raises(self, settings):
        """Resolving a non-existent prompt raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError, match="not found"):
            resolve_prompt("nonexistent_prompt")

    def test_resolve_missing_required_variable_raises(self, settings):
        """Resolving a prompt without required variables raises ValueError."""
        prompt = load_prompt("bugfix")
        if prompt.required_variable_names:
            with pytest.raises(ValueError, match="Missing required variable"):
                resolve_prompt("bugfix", {})


@pytest.mark.integration
class TestListPrompts:
    """Tests for the list prompts functionality via to_dict."""

    def test_list_prompts_to_dict(self, settings):
        """All prompts convert to dict format correctly."""
        prompts = load_all_prompts()
        result = [p.to_dict() for p in prompts.values()]

        assert isinstance(result, list)
        assert len(result) > 0

        names = {item["name"] for item in result}
        expected_names = {"bugfix", "build", "context", "investigate", "review"}
        for name in expected_names:
            assert name in names, f"Expected '{name}' in listed prompts"

    def test_prompt_dict_has_expected_keys(self, settings):
        """Each prompt dict has the expected keys."""
        prompts = load_all_prompts()
        for prompt in prompts.values():
            d = prompt.to_dict()
            assert "name" in d
            assert "description" in d
            assert "variables" in d
            assert "source_file" in d
            assert isinstance(d["variables"], list)
