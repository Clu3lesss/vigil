"""
Classification feature extractor.

Extracts: opportunity category and subtype, organization name,
role/designation, technical domain, and training program vs actual internship.
"""

import re
from typing import Optional, Literal

from vigil.schemas.opportunity import ClassificationFeatures
from vigil.core.logging import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Helper: detect if text mentions an internship/training program
# ---------------------------------------------------------------------------
INTERNSHIP_KEYWORDS = {
    "intern", "internship", "co-op", "trainee", "training program",
    "summer trainee", "graduate program", "entry-level",
}

TRAINING_KEYWORDS = {
    "training", "upskilling", "reskilling", "skill development",
    "learning program", "mentorship program",
}


def _extract_category_and_subtype(text: str) -> tuple:
    """
    Determine category (internship | placement | hackathon | scholarship | other)
    and subtype from email text using keyword heuristics.

    Returns (category: Literal[...], subtype: Optional[str]).
    """
    lowered = text.lower()

    # Hackathon detection
    if any(kw in lowered for kw in ["hackathon", "hack day", "codeathon", "hack"]):
        return "hackathon", None

    # Scholarship detection
    if any(kw in lowered for kw in ["scholarship", "grant", "funding", "fee waiver"]):
        return "scholarship", None

    # Placement detection (jobs/internships leading to placement)
    if any(kw in lowered for kw in ["placement", "job opportunity", "employment"]):
        return "placement", None

    # Internship detection
    if any(kw in lowered for kw in INTERNSHIP_KEYWORDS | TRAINING_KEYWORDS):
        # Distinguish "training program" vs "actual internship"
        if any(kw in lowered for kw in TRAINING_KEYWORDS):
            return "internship", "training program"
        return "internship", "actual internship"

    return "other", None


def _extract_organization(text: str) -> Optional[str]:
    """
    Attempt to extract organization name from the email.
    Heuristic: look for organization-like proper nouns after keywords
    like "at", "by", "from" in the body text, avoiding "From:" email headers.
    """
    # Skip lines that are "From:" email headers
    lines = text.split("\n")
    body_lines = [line for line in lines if not line.strip().lower().startswith("from:")]
    combined = " ".join(body_lines)

    # Patterns: "at OrgName", "by OrgName", "from OrgName" in body text
    # Strip trailing periods/commas from captured org name
    patterns = [
        r"\bat\s+([A-Z][a-zA-Z0-9\s&.-]{3,40}?)(?:\s|$[^\w])",
        r"\bby\s+([A-Z][a-zA-Z0-9\s&.-]{3,40}?)(?:\s|$[^\w])",
        r"\bfrom\s+([A-Z][a-zA-Z0-9\s&.-]{3,40}?)(?:\s|$[^\w])",
    ]

    for pattern in patterns:
        match = re.search(pattern, combined, re.IGNORECASE)
        if match:
            org = match.group(1).strip()
            # Remove trailing periods/commas
            org = org.rstrip(".,;:")
            # Filter criteria
            if len(org) >= 3:
                org_lower = org.lower()
                # Skip very common generic words
                if org_lower in {"apply", "here", "this", "jobs", "from", "our"}:
                    continue
                # Skip if looks like an email address
                if "@" in org:
                    continue
                # Return the first reasonable match
                return org

    return None


def _extract_role(text: str) -> Optional[str]:
    """
    Extract role/designation from email text.
    Looks for patterns like "Role: ", "Position: ", "We are looking for", etc.
    """
    role_patterns = [
        r"(?:role|position|title)\s*[:\s]+([^\n\r]{1,60})",
        r"(?:we are looking|we seek|hiring for)\s+([^\n\r]{1,60})",
        r"(?:join|part of the team)\s+(?:as|as a)?\s*([^\n\r]{1,40})",
    ]
    for pattern in role_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            role = match.group(1).strip()
            # Remove trailing punctuation
            role = role.rstrip(".,;:")
            if len(role) >= 2:
                return role
    return None


def _extract_technical_domain(text: str) -> Optional[str]:
    """
    Extract technical domain from email text using keyword matching
    against known programming languages, frameworks, and domains.
    Uses word boundary matching to avoid substring matches.
    """
    lowered = text.lower()

    # Check for programming languages mentioned (with word boundary)
    mentioned_langs = []
    from vigil.extractor.patterns import PROGRAMMING_LANGUAGES
    for lang in PROGRAMMING_LANGUAGES:
        # Use regex with word boundaries for whole-word matching
        if re.search(rf"\b{re.escape(lang)}\b", lowered):
            mentioned_langs.append(lang)

    if mentioned_langs:
        return ", ".join(mentioned_langs[:3])  # Return up to 3

    # Check for frameworks/tools (with word boundary matching)
    from vigil.extractor.patterns import FRAMEWORK_TOOLS
    mentioned_tools = []
    for fw in FRAMEWORK_TOOLS:
        if re.search(rf"\b{re.escape(fw)}\b", lowered):
            mentioned_tools.append(fw)

    if mentioned_tools:
        return ", ".join(mentioned_tools[:3])

    return None


def _is_training_vs_internship(text: str) -> Optional[str]:
    """
    Determine if the opportunity is a training program vs actual internship.
    Returns 'training_program', 'actual_internship', or None.
    """
    lowered = text.lower()
    training_matches = sum(1 for kw in TRAINING_KEYWORDS if kw in lowered)
    intern_matches = sum(1 for kw in INTERNSHIP_KEYWORDS if kw in lowered)

    if training_matches > intern_matches:
        return "training_program"
    if intern_matches > 0 and training_matches == 0:
        return "actual_internship"
    return None


def extract_classification(
    email_text: str,
    raw_body: str = "",
) -> ClassificationFeatures:
    """
    Extract classification features from email text.

    Args:
        email_text: The main email body text.
        raw_body: Optional raw body for additional pattern matching.

    Returns:
        ClassificationFeatures Pydantic instance.
    """
    combined = f"{email_text} {raw_body}"
    category, subtype = _extract_category_and_subtype(combined)
    organization = _extract_organization(combined)
    role = _extract_role(combined)
    technical_domain = _extract_technical_domain(combined)
    training_vs_internship = _is_training_vs_internship(combined)

    logger.info(
        "Classification extracted: category=%s, subtype=%s, org=%s, role=%s, "
        "tech_domain=%s, training_vs_internship=%s",
        category, subtype, organization, role, technical_domain, training_vs_internship,
    )

    return ClassificationFeatures(
        category=category,
        subtype=subtype,
        organization=organization,
        role=role,
        technical_domain=technical_domain,
        work_mode=None,  # Will be filled by quality extractor if needed
        duration=None,   # Will be filled by quality extractor if needed
    )
