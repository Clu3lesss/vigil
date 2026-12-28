"""Core configuration for Vigil."""

import os
from typing import Optional


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        self.log_level: str = os.environ.get("VIGIL_LOG_LEVEL", "INFO")
        self.environment: str = os.environ.get("VIGIL_ENV", "development")
        self.max_email_size: int = int(
            os.environ.get("VIGIL_MAX_EMAIL_SIZE", "10485760")
        )  # 10MB default


# Singleton instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """Reset the settings singleton (useful for testing)."""
    global _settings
    _settings = None
