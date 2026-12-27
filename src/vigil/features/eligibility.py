"""
Eligibility feature extractor.

Extracts: degree and branch requirements, graduation year and academic year,
minimum CGPA, and experience requirements.
"""

import re
from typing import List, Optional

from vigil.schemas.opportunity import EligibilityRequirements
from vigil.features.patterns import DEGREE_KEYWORDS, BRANCH_KEYWORDS

logger = __import__("vigil.utils.logging_config", fromlist=["get_logger"]).get_logger(__name__)


# ---------------------------------------------------------------------------
# Degree extraction helpers
# ---------------------------------------------------------------------------
def _extract_degrees(text: str) -> List[str]:
    """
    Extract degree requirements mentioned in the text.
    Looks for degree keywords like B.Tech, M.S., PhD, etc.
    """
    lowered = text.lower()
    found: set = set()

    for deg in DEGREE_KEYWORDS:
        # Match degree keywords with various patterns
        patterns = [
            r"\b" + re.escape(deg) + r"\b",
            r"(?:b\.?\s?tech|be|b\.?s?|m\.?s?|ph\.?d|mba|diploma|associate)",
        ]
        for pat in patterns:
            for match in re.finditer(pat, lowered):
                found.add(deg)
                break

    # Also detect degree patterns even if not in keyword list
    degree_patterns = [
        r"\b(b\.?tech?|b\.?s\.?|b\.?a\.?|be)\b",
        r"\b(m\.?s\.?|m\.?\.?\s?ms|mba)\b",
        r"\b(ph\.?d|doctorate)\b",
        r"\b(diploma|associate)\b",
    ]
    for pat in degree_patterns:
        for match in re.finditer(pat, lowered):
            # Extract the actual degree text
            matched = match.group(1)
            # Map to known degree names
            deg_map = {
                "b.tech": "b.tech",
                "btech": "b.tech",
                "be": "be",
                "b.s": "b.s.",
                "b.s.": "b.s.",
                "bs": "b.s.",
                "ms": "m.s.",
                "m.s.": "m.s.",
                "phd": "phd",
                "ph.d": "phd",
                "mba": "mba",
            }
            normalized = deg_map.get(matched.lower(), matched.lower())
            found.add(normalized)

    result = sorted(found)
    logger.debug("Extracted degrees: %s", result)
    return result


def _extract_branches(text: str) -> List[str]:
    """
    Extract branch/field of study requirements from the text.
    Maps detected branch keywords to canonical branch names.
    """
    lowered = text.lower()
    found: set = set()

    # Check for branch keywords
    for branch_name, keywords in BRANCH_KEYWORDS.items():
        for kw in keywords:
            if kw in lowered:
                found.add(branch_name)
                break

    # Also detect branch patterns using degree + branch context
    # Common patterns: "B.Tech CSE", "M.S. AI/ML", "Computer Science", etc.
    branch_patterns = [
        r"(?:b\.?tech|be|m\.?s)\s+([a-z\s]+?)(?=\s|$)",
        r"(?:computer science|information technology|electronics|electrical"
        r"|mechanical|physics|mathematics|data science|ai|ml|cse|it|ee|me)\b",
    ]
    for pat_idx, pat in enumerate(branch_patterns):
        for match in re.finditer(pat, lowered):
            # Pattern 0 has a capture group for the branch name, pattern 1 doesn't
            if pat_idx == 0:
                segment = match.group(1).strip() if match.groups() else match.group(0).strip()
            else:
                segment = match.group(0).strip()
            if len(segment) >= 2:
                # Try to map it
                for branch_name, keywords in BRANCH_KEYWORDS.items():
                    if any(kw in segment for kw in keywords):
                        found.add(branch_name)
                        break
                if segment not in found and len(segment) < 30:
                    found.add(segment)

    result = sorted(found)
    logger.debug("Extracted branches: %s", result)
    return result


def _extract_graduation_year(text: str) -> Optional[int]:
    """
    Extract graduation year from the text.
    Looks for patterns like "graduation year: 2027", "passing out: 2025", etc.
    """
    lowered = text.lower()

    # Year patterns after graduation-related keywords
    grad_patterns = [
        r"(?:graduation|passing out|degree|completion)\s+(?:year|):?\s*(\d{4})",
        r"(?:grad|pass out)\s+(\d{4})",
        r"(\d{4})\s+(?:batch| graduating| pass)",
    ]

    for pat in grad_patterns:
        match = re.search(pat, lowered)
        if match:
            try:
                year = int(match.group(1))
                if 2000 <= year <= 2100:
                    return year
            except ValueError:
                continue

    return None


def _extract_academic_year(text: str) -> Optional[int]:
    """
    Extract current academic year from the text.
    Looks for patterns like "current year: 3", "year 3", "3rd year", etc.
    """
    lowered = text.lower()

    academic_patterns = [
        r"(?:current|ongoing|present)\s+year\s*[:\s]+(\d)",
        r"\b(\d)(?:st|nd|rd|th)\s+year",
        r"year\s*[:\s]+(\d)",
    ]

    for pat in academic_patterns:
        match = re.search(pat, lowered)
        if match:
            try:
                year = int(match.group(1))
                if 1 <= year <= 5:
                    return year
            except ValueError:
                continue

    return None


def _extract_min_cgpa(text: str) -> Optional[float]:
    """
    Extract minimum CGPA requirement from the text.
    """
    lowered = text.lower()

    cgpa_patterns = [
        r"(?:min|cgpa|grade)\s*[:\s]+(\d+(?:\.\d+)?)",
        r"cgpa[:\s]+(\d+(?:\.\d+)?)",
        r"minimum.*?([\d.]+)\s*(?:cgpa|grade)",
        r"([\d.]+)\s*(?:cgpa|gradepoint)?\s*(?:required|needed)",
    ]

    for pat in cgpa_patterns:
        match = re.search(pat, lowered)
        if match:
            try:
                cgpa = float(match.group(1))
                if 0.0 <= cgpa <= 10.0:
                    return cgpa
            except ValueError:
                continue

    return None


def _extract_experience_years(text: str) -> Optional[int]:
    """
    Extract required experience in years from the text.
    """
    lowered = text.lower()

    exp_patterns = [
        r"(?:minimum|required|at least)\s+(?:(\d+)\s*)?(?:years?|yrs?|experience)",
        r"(\d+)\s+(?:years?|yrs?)\s+(?:of\s+)?experience",
        r"(?:experience|exp)[:\s]+(\d+)",
    ]

    for pat in exp_patterns:
        match = re.search(pat, lowered)
        if match:
            # Some patterns have optional group for the number
            if match.lastindex and match.group(1):
                try:
                    return int(match.group(1))
                except ValueError:
                    pass
            elif not match.group(1):
                # Pattern without captured number but matches keywords
                # Look for "2 years experience" pattern nearby
                start = max(0, match.start() - 50)
                segment = text[start:match.end()]
                num_match = re.search(r"(\d+)", segment)
                if num_match:
                    try:
                        return int(num_match.group(1))
                    except ValueError:
                        pass

    return None


# ---------------------------------------------------------------------------
# Main extraction function
# ---------------------------------------------------------------------------
def extract_eligibility(
    email_text: str,
    raw_body: str = "",
) -> EligibilityRequirements:
    """
    Extract eligibility requirements features from email text.

    Args:
        email_text: The main email body text.
        raw_body: Optional raw body for additional pattern matching.

    Returns:
        EligibilityRequirements Pydantic instance.
    """
    combined = f"{email_text} {raw_body}"

    degrees = _extract_degrees(combined)
    branches = _extract_branches(combined)
    graduation_year = _extract_graduation_year(combined)
    academic_year = _extract_academic_year(combined)
    min_cgpa = _extract_min_cgpa(combined)
    min_experience_months = _extract_experience_years(combined) * 12 if _extract_experience_years(combined) else None

    logger.info(
        "Eligibility extracted: degrees=%d, branches=%d, grad_year=%s, "
        "acad_year=%s, min_cgpa=%s, exp_months=%s",
        len(degrees), len(branches), graduation_year, academic_year, min_cgpa, min_experience_months,
    )

    return EligibilityRequirements(
        degrees=degrees,
        branches=branches,
        academic_years=[academic_year] if academic_year else [],
        graduation_batches=[graduation_year] if graduation_year else [],
        min_cgpa=min_cgpa,
        min_experience_months=min_experience_months,
        target_institutions=[],
        location_restrictions=[],
    )