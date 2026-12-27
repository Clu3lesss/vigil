"""
Opportunity Quality feature extractor.

Extracts: duration, work mode and location, mentorship, real-world project involvement,
certification and placement assistance, and promotional language / red flags.
"""

import re
from typing import List, Optional

from vigil.schemas.opportunity import QualityFeatures
from vigil.features.patterns import (
    DURATION_PATTERNS, WORK_MODE_PATTERNS,
    QUALITY_RED_FLAG_PATTERNS,
)

logger = __import__("vigil.utils.logging_config", fromlist=["get_logger"]).get_logger(__name__)


# ---------------------------------------------------------------------------
# Duration extraction
# ---------------------------------------------------------------------------
def _extract_duration(text: str) -> Optional[str]:
    """
    Extract duration from the text using patterns like "6 months", "3 years", etc.
    """
    lowered = text.lower()

    for pat in DURATION_PATTERNS:
        match = re.search(pat, lowered)
        if match:
            # Return the full matched duration text
            return match.group(0).strip()

    # Also try generic "X months/Y years" pattern
    generic = re.search(r"(\d+)\s*(?:months?|yr(?:ear)?s?|y[e]ars?)\b", lowered)
    if generic:
        return generic.group(0).strip()

    logger.debug("No duration detected")
    return None


# ---------------------------------------------------------------------------
# Work mode extraction
# ---------------------------------------------------------------------------
def _extract_work_mode(text: str) -> Optional[Literal["remote", "in-office", "hybrid"]]:
    """
    Extract work mode from the text.
    """
    lowered = text.lower()

    for mode, patterns in WORK_MODE_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, lowered):
                logger.debug("Detected work mode: %s", mode)
                return mode

    logger.debug("No work mode detected, returning None")
    return None


# ---------------------------------------------------------------------------
# Red flag detection
# ---------------------------------------------------------------------------
def _detect_red_flags(text: str) -> List[str]:
    """
    Detect promotional language and potential red flags in the email text.
    Returns list of red flag types found.
    """
    lowered = text.lower()
    found: list = []

    for pat in QUALITY_RED_FLAG_PATTERNS:
        if re.search(pat, lowered):
            # Map pattern to a red flag category label
            if "pay to get" in pat.lower() or "pay for" in pat.lower():
                if "red_flag_pay" not in found:
                    found.append("red_flag_pay")
            elif "guaranteed" in pat.lower() and "job" in pat.lower():
                if "red_flag_job_guarantee" not in found:
                    found.append("red_flag_job_guarantee")
            elif "urgent" in pat.lower() or "asap" in pat.lower():
                if "red_flag_urgent" not in found:
                    found.append("red_flag_urgent")
            elif "click" in pat.lower():
                if "red_flag_click" not in found:
                    found.append("red_flag_click")
            else:
                if pat not in found:
                    found.append(pat)

    logger.debug("Red flags detected: %s", found)
    return found


# ---------------------------------------------------------------------------
# Mentorship and project involvement detection
# ---------------------------------------------------------------------------
def _extract_mentorship(text: str) -> bool:
    """
    Detect if mentorship is offered.
    """
    lowered = text.lower()
    mentorship_kw = {
        "mentor", "mentorship", "guided", "supervised",
        "learning guidance", "career guidance",
    }
    found = any(kw in lowered for kw in mentorship_kw)
    logger.debug("Mentorship detected: %s", found)
    return found


def _extract_project_involvement(text: str) -> bool:
    """
    Detect if the opportunity involves real-world project work.
    """
    lowered = text.lower()
    project_kw = {
        "project", "real-world", "hands-on", "build",
        "deliverable", "portfolio", "code project",
    }
    found = any(kw in lowered for kw in project_kw)
    logger.debug("Project involvement detected: %s", found)
    return found


def _extract_certification(text: str) -> bool:
    """
    Detect if certification is offered upon completion.
    """
    lowered = text.lower()
    cert_kw = {
        "certification", "certificate", "credential",
        "completion certificate", "certificate of completion",
    }
    found = any(kw in lowered for kw in cert_kw)
    logger.debug("Certification detected: %s", found)
    return found


def _extract_placement_assistance(text: str) -> bool:
    """
    Detect if placement assistance is offered.
    """
    lowered = text.lower()
    placement_kw = {
        "placement", "job placement", "career placement",
        "placement assistance", "placement support",
    }
    found = any(kw in lowered for kw in placement_kw)
    logger.debug("Placement assistance detected: %s", found)
    return found


# ---------------------------------------------------------------------------
# Main extraction function
# ---------------------------------------------------------------------------
def extract_quality(
    email_text: str,
    raw_body: str = "",
) -> QualityFeatures:
    """
    Extract opportunity quality features from email text.

    Args:
        email_text: The main email body text.
        raw_body: Optional raw body for additional pattern matching.

    Returns:
        QualityFeatures Pydantic instance.
    """
    combined = f"{email_text} {raw_body}"

    duration = _extract_duration(combined)
    work_mode = _extract_work_mode(combined)
    has_mentorship = _extract_mentorship(combined)
    has_project_involvement = _extract_project_involvement(combined)
    has_certification = _extract_certification(combined)
    has_placement_assistance = _extract_placement_assistance(combined)
    red_flags = _detect_red_flags(combined)
    is_promotional = len(red_flags) > 0

    logger.info(
        "Quality extracted: duration=%s, work_mode=%s, mentorship=%s, "
        "project_involvement=%s, certification=%s, placement_assistance=%s, "
        "red_flags=%d, is_promotional=%s",
        duration, work_mode, has_mentorship, has_project_involvement,
        has_certification, has_placement_assistance, len(red_flags), is_promotional,
    )

    return QualityFeatures(
        description=None,  # Could be filled from full text summary
        responsibilities=[],
        project_details=None,
        has_training=False,  # Separate from internship/training detection
        has_certifications=has_certification,
        has_placement_assistance=has_placement_assistance,
        has_mentorship=has_mentorship,
        is_direct_recruitment=False,  # Will be determined separately
        is_promotional=is_promotional,
    )