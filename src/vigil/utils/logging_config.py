import logging
import sys
from typing import Optional

def get_logger(name: str) -> logging.Logger:
    """Configures and returns a logger instance."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] [%(name)s] [%(process)d] %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
