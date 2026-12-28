"""
Eligibility feature extractor.

Extracts: degree, branch, graduation year, CGPA, experience requirements.
"""

import re
from typing import List, Optional

from vigil.schemas.opportunity import EligibilityRequirements
from vigil.core.logging import get_logger
from vigil.extractor.patterns import DEGREE_KEYWORDS, BRANCH_KEYWORDS

logger = get_logger(__name__)


def _extract_degrees(text: str) -> List[str]:
    """
    Extract degree keywords from email text.
    """
    lowered = text.lower()
    found: set = set()

    for kw in DEGREE_KEYWORDS:
        # Use word boundary matching
        pattern = rf"\b{re.escape(kw)}\b"
        if re.search(pattern, lowered):
            found.add(kw)

    # Also look for degree patterns like "B.Tech", "M.S.", etc.
    degree_pattern = r"\b(B\.?Tech|B\.?B\.?A|B\.?S\.?|M\.?S\.?|M\.?A\.?|MBA|Ph\.?D\.?|Ph\.?d|doctorate|diploma|associate)\b"
    for match in re.finditer(degree_pattern, lowered):
        found.add(match.group(1).lower())

    return sorted(found)


def _extract_branches(text: str) -> List[str]:
    """
    Extract branch/field of study keywords from email text.
    """
    lowered = text.lower()
    found: set = set()

    for branch_name, keywords in BRANCH_KEYWORDS.items():
        for kw in keywords:
            pattern = rf"\b{re.escape(kw)}\b"
            if re.search(pattern, lowered):
                found.add(branch_name)
                break  # Only add branch name once

    return sorted(found)


def _extract_graduation_year(text: str) -> Optional[int]:
    """
    Extract graduation year from email text.
    Looks for patterns like "Graduation: 2025", "Graduated 2023", etc.
    """
    lowered = text.lower()
    year_pattern = r"(?:graduation|graduat|passed|completion)[:\s]+(\d{4})"
    match = re.search(year_pattern, lowered)
    if match:
        year = int(match.group(1))
        if 2000 <= year <= 2100:
            return year
    return None


def _extract_cgpa(text: str) -> Optional[float]:
    """
    Extract CGPA from email text.
    Looks for patterns like "CGPA: 8.5", "GPA: 3.5", etc.
    """
    lowered = text.lower()
    cgpa_patterns = [
        r"cgpa[:\s]+([0-9]\.[0-9])",
        r"gpa[:\s]+([0-9]\.[0-9])",
        r"grade[:\s]+([0-9]\.[0-9])",
    ]
    for pattern in cgpa_patterns:
        match = re.search(pattern, lowered)
        if match:
            try:
                cgpa = float(match.group(1))
                if 0.0 <= cgpa <= 10.0:
                    return cgpa
            except ValueError:
                continue
    return None


def _extract_experience(text: str) -> Optional[int]:
    """
    Extract required experience in months from email text.
    Looks for patterns like "2+ years experience", "3 years exp", etc.
    """
    lowered = text.lower()
    exp_patterns = [
        r"([0-9]+)\s*\+?\s*years?\s*experience",
        r"[0-9]+\+\s*years?\s*exp",
        r"min[.\s]+[0-9]+\s*years?\s*of\s*experience",
    ]
    for pattern in exp_patterns:
        match = re.search(pattern, lowered)
        if match:
            try:
                years = int(match.group(1))
                return years * 12  # Convert to months
            except ValueError:
                continue
    return None


def extract_eligibility(
    email_text: str,
    raw_body: str = "",
) -> EligibilityRequirements:
    """
    Extract eligibility features from email text.

    Args:
        email_text: The main email body text.
        raw_body: Optional raw body for additional pattern matching.

    Returns:
        EligibilityRequirements Pydantic instance.
    """
    combined = f"{email_text} {raw_body}"

    degrees = _extract_degrees(combined)
    branches = _extract_branches(combined)
    grad_year = _extract_graduation_year(combined)
    min_cgpa = _extract_cgpa(combined)
    min_experience_months = _extract_experience(combined)

    logger.info(
        "Eligibility extracted: degrees=%d, branches=%d, grad_year=%s, "
        "min_cgpa=%s, exp_months=%s",
        len(degrees), len(branches), grad_year, min_cgpa, min_experience_months,
    )

    return EligibilityRequirements(
        degrees=degrees,
        branches=branches,
        academic_years=[],
        graduation_batches=[],
        min_cgpa=min_cgpa,
        min_experience_months=min_experience_months,
        target_institutions=[],
        location_restrictions=[],
    )
