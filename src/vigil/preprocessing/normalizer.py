import re
from typing import Dict

def normalize_whitespace(text: str) -> str:
    """Collapse consecutive whitespace and strip surrounding spaces."""
    return re.sub(r"\s+", " ", text).strip()

def normalize_encoding(text: str, encoding: str = "utf-8") -> str:
    """Decode bytes if needed and normalize to UTF‑8."""
    if isinstance(text, bytes):
        return text.decode(encoding, errors="replace")
    return text