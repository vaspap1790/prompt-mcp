# prompt-mcp — MCP Server for Prompt Resolution

An MCP (Model Context Protocol) server that resolves reusable prompt templates from YAML files. It exposes prompts through two standard MCP capabilities — **Tools** and **Prompts** — so any MCP-compatible client can discover and invoke prompts by name with variable substitution.

## Quick Start

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and set PROMPTS_DIR to your prompt YAML directory
```

### 3. Add to your MCP client

Add the server to your client's MCP configuration. For example, in a `mcp.json` file:

```json
{
  "mcpServers": {
    "prompt_resolver": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/prompt-mcp",
        "run",
        "-m",
        "src"
      ]
    }
  }
}
```

### 4. Verify

After configuring the client, the server should appear with its tools and prompts available. You may need to restart the client for config changes to take effect.

## Capabilities

prompt-mcp exposes the same prompt data through two MCP capabilities. Clients can use whichever their implementation supports.

### Tools

For clients that support MCP Tools (LLM-controlled function calls).

#### `resolve_prompt`

Resolve a prompt template by name with optional variable substitution.

**Input:**

```json
{
  "name": "bugfix",
  "variables": {
    "ticket_id": "SEN-2456"
  }
}
```

**Output:** The fully resolved prompt text with all `{{variable}}` placeholders replaced and `{{>partial}}` includes expanded.

#### `list_prompts`

List all available prompt templates with their names and required variables.

**Input:** _(none)_

**Output:**

```json
[
  {
    "name": "bugfix",
    "description": "Focused bug fix workflow with minimal changes and regression testing",
    "variables": [
      { "name": "ticket_id", "description": "Jira ticket ID (e.g., SEN-2456)" }
    ],
    "source_file": "bugfix.yml"
  },
  {
    "name": "review",
    "description": "Code review with auto-detection of changes and quality checks",
    "variables": [],
    "source_file": "review.yml"
  }
]
```

### Prompts

For clients that support MCP Prompts (user-controlled templates, typically surfaced as slash commands or menu items).

#### `prompts/list`

Returns all available prompts with their names, descriptions, and declared arguments. Clients use this for discovery and autocompletion.

#### `prompts/get`

Resolves a specific prompt by name with the provided arguments. Returns the fully resolved text as a `PromptMessage` with role `user`. Partials are expanded first, then variables are substituted.

## Architecture

```
prompt-mcp/
├── src/
│   ├── __main__.py           # Entry point (stdio MCP server)
│   ├── server.py             # create_server(), tools + prompts handlers
│   ├── config/
│   │   └── settings.py       # Settings dataclass (PROMPTS_DIR from env)
│   ├── tools/
│   │   ├── registry.py       # Tool definitions + routing
│   │   ├── resolve_prompt.py # Tool handler: resolve a prompt by name + vars
│   │   └── list_prompts.py   # Tool handler: list available prompts
│   ├── models/
│   │   └── prompt.py         # Prompt, PromptVariable dataclasses
│   ├── services/
│   │   └── prompt_loader.py  # YAML loading, partial resolution, variable substitution
│   └── utils/
│       ├── error_handler.py  # Argument validation
│       └── json_serializer.py
└── tests/
    └── test_integration/
        ├── test_prompts.py       # Integration tests for prompt loading and resolution
        └── test_mcp_prompts.py   # Integration tests for MCP Prompts handlers
```

**Key patterns:**

- **Config singleton** — `get_settings()` loads `PROMPTS_DIR` from environment once
- **Module-level cache** — YAML files are parsed once on first access (no hot-reload)
- **Tool registry** — Centralized tool definitions and routing with error wrapping
- **Service layer** — `prompt_loader.py` handles all YAML parsing, partial resolution, and variable substitution
- **Dual capability** — Both Tools and Prompts handlers delegate to the same service layer, ensuring identical results
- **Error propagation** — Services raise exceptions; the tool registry catches and returns `TextContent` errors

## YAML Prompt Format

Prompt YAML files follow this structure:

```yaml
name: bugfix
description: Focused bug fix workflow with minimal changes and regression testing

variables:
  - name: ticket_id
    description: "Jira ticket ID (e.g., SEN-2456)"

prompt: |
  Fix bug {{ticket_id}}:
  ## Phase 1: Information Gathering
  1. Fetch ticket from Jira MCP: get_ticket("{{ticket_id}}")
  ...
  ## Phase 3: Branch Setup
  {{>branch-setup}}
```

- **`name`**: prompt identifier used by `resolve_prompt` and `prompts/get` (falls back to filename stem if omitted)
- **`description`**: human-readable summary shown by `list_prompts` and `prompts/list`
- **`variables`**: list of `{name, description}` pairs; use empty list `[]` if none
- **`prompt`**: template text with `{{variable_name}}` placeholders and `{{>partial-name}}` includes

### Partials

Reusable content blocks can be placed in a `partials/` subdirectory under `PROMPTS_DIR`. Prompts reference them with Mustache-style `{{>partial-name}}` syntax.

```yaml
# partials/branch-setup.yml
name: branch-setup
description: Git branch setup with release branch detection
content: |
  Check git status and current branch:
  ...
```

Resolution is two-pass: partials are expanded first, then variables are substituted. This means partials can contain `{{variable}}` placeholders and they resolve correctly.

## Development

### Run the server locally

```bash
uv run python -m src
```

### Run tests

```bash
# Ensure PROMPTS_DIR is set (via .env or environment)
uv run pytest

# With coverage
uv run pytest --cov=src --cov-report=term-missing

# Integration tests only
uv run pytest -m integration
```

### Project requirements

- Python >= 3.12
- Package manager: `uv` with hatchling build backend
- MCP transport: stdio only
