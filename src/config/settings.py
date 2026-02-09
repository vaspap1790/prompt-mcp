"""Application settings loaded from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Application configuration settings.

    Attributes:
        prompts_dir: Absolute path to the directory containing prompt YAML files
    """

    prompts_dir: Path

    @classmethod
    def from_env(cls, env_file: Optional[Path] = None) -> "Settings":
        """Load settings from environment file.

        Args:
            env_file: Optional explicit path to a .env file.

        Returns:
            A Settings instance with values loaded from the environment.

        Raises:
            ValueError: If required environment variables are missing or invalid.
        """
        if env_file and env_file.exists():
            load_dotenv(env_file)
        else:
            for path in [Path(".env"), Path(__file__).parent.parent.parent / ".env"]:
                if path.exists():
                    load_dotenv(path)
                    break

        prompts_dir = os.getenv("PROMPTS_DIR")

        if not prompts_dir:
            raise ValueError(
                "Missing required environment variable: PROMPTS_DIR. "
                "Set it to the absolute path of the directory containing prompt YAML files."
            )

        prompts_path = Path(prompts_dir)
        if not prompts_path.is_dir():
            raise ValueError(
                f"PROMPTS_DIR does not exist or is not a directory: {prompts_dir}"
            )

        return cls(prompts_dir=prompts_path)


# Singleton instance
_settings: Optional[Settings] = None


def get_settings(env_file: Optional[Path] = None) -> Settings:
    """Get or create the singleton Settings instance.

    Args:
        env_file: Optional explicit path to a .env file.

    Returns:
        The singleton Settings instance.
    """
    global _settings
    if _settings is None:
        _settings = Settings.from_env(env_file)
    return _settings
