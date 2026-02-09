"""Pytest configuration and shared fixtures."""

import pytest
from pathlib import Path


@pytest.fixture
def project_root():
    """Return the project root directory."""
    return Path(__file__).parent.parent


@pytest.fixture
def env_file(project_root):
    """Return the path to the .env file."""
    return project_root / ".env"


@pytest.fixture
def settings():
    """Return the application settings singleton, resetting it first for test isolation."""
    import src.config.settings as settings_module
    settings_module._settings = None
    from src.config import get_settings
    result = get_settings()
    yield result
    settings_module._settings = None
