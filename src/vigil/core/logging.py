"""Centralized logging configuration for Vigil."""

import logging
import sys
from typing import Optional

# Module-level flag to prevent re-configuration
_configured = False

def configure_logging(
    level: Optional[str] = None,
    format_string: Optional[str] = None,
    json_format: bool = False,
) -> None:
    """
    Configure centralized logging for the Vigil application.

    Must be called once at application startup. Subsequent calls are ignored
    to prevent duplicate handlers and log messages.

    Args:
        level: Log level string ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL').
               Defaults to 'INFO' from ENV var or 'WARNING' in tests.
        format_string: Custom format string. If None, a default format is used.
        json_format: If True, output structured JSON logs suitable for AWS Lambda/CloudWatch.
    """
    global _configured
    if _configured:
        return

    # Determine log level
    if level is None:
        level = os.environ.get('VIGIL_LOG_LEVEL', 'INFO')

    numeric_level = getattr(logging, level.upper(), logging.INFO)

    # Determine format
    if format_string is None:
        if json_format:
            format_string = (
                '{"timestamp":"%(asctime)s","level":"%(levelname)s","module":"%(name)s",'
                '"process":%(process)d,"message":"%(message)s"}'
            )
        else:
            format_string = (
                '[%(asctime)s] [%(levelname)s] [%(name)s] [%(process)d] %(message)s'
            )

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Remove any existing handlers to prevent duplicates
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(format_string)
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)

    # Set specific loggers
    _setup_module_loggers(numeric_level)

    _configured = True

def _setup_module_loggers(level: int) -> None:
    """Set up loggers for key Vigil modules."""
    # Get logger for each module and set appropriate level
    modules = [
        'vigil.core',
        'vigil.extractor',
        'vigil.scoring_policy',
        'vigil.api',
        'vigil.parser',
        'vigil.schemas',
    ]

    for module_name in modules:
        logger = logging.getLogger(module_name)
        logger.setLevel(level)
        # Don't add handlers here - they're configured at root level
        # Just ensure they propagate to root

def get_logger(name: str) -> logging.Logger:
    """
    Get a module-level logger.

    This is the preferred way to obtain loggers within Vigil modules.
    Loggers should be obtained at module level using:

    ```python
    logger = get_logger(__name__)
    ```

    Args:
        name: Typically `__name__` from the calling module.

    Returns:
        A configured logging.Logger instance.
    """
    logger = logging.getLogger(name)
    return logger
