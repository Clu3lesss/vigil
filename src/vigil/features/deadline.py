"""
Deadline feature extractor.

Extracts: application deadline, application links, and explicit vs vague urgency.
"""

import re
from datetime import datetime
from typing import List, Optional

from vigil.schemas.opportunity import DeadlineFeatures
from vigil.features.patterns import DEADLINE_PATTERNS, URGENT_KEYWORDS, VAGUE_URGENCY_KEYWORDS

logger = __import__("vigil.utils.logging_config", fromlist=["get_logger"]).get_logger(__name__)


# ---------------------------------------------------------------------------
# Deadline parsing
# ---------------------------------------------------------------------------
def _parse_deadline_date(date_str: str) -> Optional[datetime]:
    """
    Parse a deadline date string into a datetime object.
    Handles various date formats.
    """
    if not date_str:
        return None

    date_str = date_str.strip()

    # Try common date formats
    # Format: "Jan 15, 2024" or "15 January 2024"
    month_names = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }

    # Try "Month Day, Year" format
    for month_abbr, month_num in month_names.items():
        pattern = rf"{month_abbr}\s+(\d{{1,2}}),\s*(\d{{4}})"
        match = re.search(pattern, date_str, re.IGNORECASE)
        if match:
            try:
                day = int(match.group(1))
                year = int(match.group(2))
                if 1 <= day <= 31 and 2000 <= year <= 2100:
                    from datetime import datetime
                    return datetime(year, month_num, day)
            except ValueError:
                continue

    # Try "Day Month Year" format
    for month_abbr, month_num in month_names.items():
        pattern = rf"(\d{{1,2}})\s+{month_abbr}\s+(\d{{4}})"
        match = re.search(pattern, date_str, re.IGNORECASE)
        if match:
            try:
                day = int(match.group(1))
                year = int(match.group(2))
                if 1 <= day <= 31 and 2000 <= year <= 2100:
                    from datetime import datetime
                    return datetime(year, month_num, day)
            except ValueError:
                continue

    # Try "YYYY-MM-DD" or "YYYY/MM/DD" format
    for pattern in [r"(\d{{4}})[-/](\d{{1,2}})[-/](\d{{1,2}})", r"(\d{{4}})/(\d{{1,2}})/(\d{{1,2}})"]:
        match = re.search(pattern, date_str)
        if match:
            try:
                year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
                if 2000 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31:
                    from datetime import datetime
                    return datetime(year, month, day)
            except ValueError:
                continue

    # Try "DD/MM/YYYY" or "MM/DD/YYYY"
    for pattern in [r"(\d{1,2})/(\d{1,2})/(\d{4})"]:
        match = re.search(pattern, date_str)
        if match:
            try:
                a, b, c = int(match.group(1)), int(match.group(2)), int(match.group(3))
                # Assume DD/MM/YYYY if first number <= 12, else MM/DD/YYYY
                if a <= 12 and b <= 12:
                    # Ambiguous - try both
                    try:
                        return datetime(c, a, b)  # DD/MM/YYYY
                    except ValueError:
                        pass
                    try:
                        return datetime(c, b, a)  # MM/DD/YYYY
                    except ValueError:
                        pass
                elif a <= 12:
                    # Likely MM/DD/YYYY
                    try:
                        return datetime(c, a, b)
                    except ValueError:
                        pass
            except ValueError:
                continue

    logger.warning("Could not parse deadline date from: %s", date_str)
    return None


# ---------------------------------------------------------------------------
# Urgency detection
# ---------------------------------------------------------------------------
def _detect_urgency(text: str) -> tuple:
    """
    Detect urgency level from text.
    Returns (explicit_urgency: bool, urgency_level: Optional[str]).
    """
    lowered = text.lower()

    if any(kw in lowered for kw in URGENT_KEYWORDS):
        # Check if it's vague or explicit
        if any(kw in lowered for kw in VAGUE_URGENCY_KEYWORDS):
            return True, "vague"
        return True, "explicit"

    return False, None


# ---------------------------------------------------------------------------
# Main extraction function
# ---------------------------------------------------------------------------
def extract_deadline(
    email_text: str,
    body_text: str,
    body_html: Optional[str] = None,
) -> DeadlineFeatures:
    """
    Extract deadline features from email text.

    Args:
        email_text: The main email body text (for searching deadline patterns).
        body_text: The plain-text body (for deadline date parsing).
        body_html: Optional HTML body.

    Returns:
        DeadlineFeatures Pydantic instance.
    """
    combined = f"{email_text} {body_text}"

    # Extract deadline date
    deadline: Optional[datetime] = None
    apply_links: List[str] = []

    # Search for deadline patterns in the text
    for pat in DEADLINE_PATTERNS:
        match = re.search(pat, combined, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip() if match.groups() else match.group(0).strip()
            # Try to parse as a date
            parsed = _parse_deadline_date(extracted)
            if parsed:
                deadline = parsed
                break

    # If no specific date found via patterns, try to find a year/month pattern
    if deadline is None:
        year_match = re.search(r"\b(20\d{2})\b", combined)
        if year_match:
            year = int(year_match.group(1))
            # Heuristic: if year is mentioned near deadline-related words
            context = combined[max(0, year_match.start() - 50):year_match.end() + 50]
            if any(kw in context.lower() for kw in ["deadline", "apply by", "last date"]):
                # Create a reasonable deadline (end of that year or specified month)
                # For now, set to Dec 31 of that year if no month specified
                from datetime import datetime
                deadline = datetime(year, 12, 31)

    # Extract application links from HTML body
    if body_html:
        link_pattern = re.compile(r"https?://([^\s'\"<>]+)")
        for match in link_pattern.finditer(body_html):
            link = match.group(1)
            if link.startswith("http"):
                apply_links.append(link)

    # If no links found in HTML, try body text
    if not apply_links:
        text_links = re.findall(r"https?://[^\s]+", body_text)
        apply_links = list(set(text_links))

    # Detect urgency
    explicit_urgency, urgency_level = _detect_urgency(combined)

    logger.info(
        "Deadline extracted: deadline=%s, apply_links=%d, "
        "explicit_urgency=%s, urgency_level=%s",
        deadline, len(apply_links), explicit_urgency, urgency_level,
    )

    return DeadlineFeatures(
        deadline=deadline,
        original_text=None,
        apply_links=apply_links,
    )