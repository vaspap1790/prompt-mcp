"""Integration tests for the MCP Prompts capability handlers.

These tests verify that the prompts/list and prompts/get protocol handlers
return correctly structured results by calling the server handlers directly.
"""

import pytest

from mcp.types import (
    GetPromptRequest,
    GetPromptRequestParams,
    GetPromptResult,
    ListPromptsRequest,
    ListPromptsResult,
    Prompt as MCPPrompt,
    PromptMessage,
    TextContent,
)

from src.server import create_server
import src.services.prompt_loader as prompt_loader_module


@pytest.fixture(autouse=True)
def clear_cache():
    """Clear the prompt and partials caches before each test."""
    prompt_loader_module._prompt_cache = None
    prompt_loader_module._partials_cache = None
    yield
    prompt_loader_module._prompt_cache = None
    prompt_loader_module._partials_cache = None


@pytest.fixture
def server(settings):
    """Create a configured MCP server instance."""
    return create_server()


async def _list_prompts(server) -> ListPromptsResult:
    """Helper: call the prompts/list handler and unwrap the result."""
    request = ListPromptsRequest(method="prompts/list")
    result = await server.request_handlers[ListPromptsRequest](request)
    return result.root


async def _get_prompt(server, name: str, arguments: dict[str, str] | None = None) -> GetPromptResult:
    """Helper: call the prompts/get handler and unwrap the result."""
    request = GetPromptRequest(
        method="prompts/get",
        params=GetPromptRequestParams(name=name, arguments=arguments),
    )
    result = await server.request_handlers[GetPromptRequest](request)
    return result.root


@pytest.mark.integration
class TestListPrompts:
    """Tests for the prompts/list handler."""

    @pytest.mark.asyncio
    async def test_returns_list_of_mcp_prompts(self, server):
        """The handler returns a list of MCPPrompt objects."""
        result = await _list_prompts(server)

        assert isinstance(result, ListPromptsResult)
        assert len(result.prompts) > 0
        for p in result.prompts:
            assert isinstance(p, MCPPrompt)
            assert isinstance(p.name, str)
            assert len(p.name) > 0

    @pytest.mark.asyncio
    async def test_contains_expected_prompt_names(self, server):
        """The expected prompt names are present in the listing."""
        result = await _list_prompts(server)
        names = {p.name for p in result.prompts}

        expected = {"bugfix", "build", "context", "investigate", "review"}
        for name in expected:
            assert name in names, f"Expected prompt '{name}' not found. Got: {names}"

    @pytest.mark.asyncio
    async def test_bugfix_has_ticket_id_argument(self, server):
        """The bugfix prompt declares a ticket_id argument."""
        result = await _list_prompts(server)

        bugfix = next(p for p in result.prompts if p.name == "bugfix")
        assert bugfix.arguments is not None
        arg_names = [a.name for a in bugfix.arguments]
        assert "ticket_id" in arg_names

        ticket_arg = next(a for a in bugfix.arguments if a.name == "ticket_id")
        assert ticket_arg.required is True

    @pytest.mark.asyncio
    async def test_review_has_no_arguments(self, server):
        """The review prompt has no required arguments."""
        result = await _list_prompts(server)

        review = next(p for p in result.prompts if p.name == "review")
        assert review.arguments is None

    @pytest.mark.asyncio
    async def test_prompts_have_descriptions(self, server):
        """Every prompt has a non-empty description."""
        result = await _list_prompts(server)

        for p in result.prompts:
            assert p.description, f"Prompt '{p.name}' has no description"


@pytest.mark.integration
class TestGetPrompt:
    """Tests for the prompts/get handler."""

    @pytest.mark.asyncio
    async def test_returns_result_with_messages(self, server):
        """Getting a valid prompt returns a GetPromptResult with messages."""
        result = await _get_prompt(server, "review")

        assert isinstance(result, GetPromptResult)
        assert len(result.messages) > 0
        assert result.messages[0].role == "user"
        assert isinstance(result.messages[0].content, TextContent)
        assert len(result.messages[0].content.text) > 0

    @pytest.mark.asyncio
    async def test_resolves_variables(self, server):
        """Getting a prompt with arguments substitutes variables correctly."""
        result = await _get_prompt(server, "bugfix", {"ticket_id": "TEST-999"})

        text = result.messages[0].content.text
        assert "TEST-999" in text
        assert "{{ticket_id}}" not in text

    @pytest.mark.asyncio
    async def test_resolves_partials(self, server):
        """Getting a prompt expands partial includes."""
        result = await _get_prompt(server, "bugfix", {"ticket_id": "TEST-999"})

        text = result.messages[0].content.text
        # Partials should be resolved — no {{>...}} markers left
        assert "{{>" not in text
        # Content from gather-context partial should be present
        assert "get_ticket" in text

    @pytest.mark.asyncio
    async def test_unknown_name_raises(self, server):
        """Getting a non-existent prompt raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError, match="not found"):
            await _get_prompt(server, "nonexistent_prompt")

    @pytest.mark.asyncio
    async def test_missing_variable_raises(self, server):
        """Getting a prompt without required variables raises ValueError."""
        with pytest.raises(ValueError, match="Missing required variable"):
            await _get_prompt(server, "bugfix", {})
