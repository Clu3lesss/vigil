"""
Main feature extraction layer for the Vigil opportunity ranking pipeline.

This module orchestrates the extraction of all feature groups from raw email content:
  - Classification (category, organization, role, technical domain, training vs internship)
  - Technical Skills (programming languages, frameworks, required/preferred)
  - Eligibility (degree, branch, graduation year, CGPA, experience)
  - Compensation (min/max amount, currency, frequency, guaranteed vs performance)
  - Opportunity Quality (duration, work mode, mentorship, projects, certs, red flags)
  - Sender Information (domain, identity, auth, apply link domains)
  - Deadline (application deadline, links, urgency detection)

The extraction is deterministic, using regex, keyword dictionaries, and
rule-based NLP techniques. Each feature group is extracted by an
independent module, keeping extraction logic separated from scoring logic.

All extractors return the existing Pydantic schemas (ExtractedFeatures,
ClassificationFeatures, SkillFeatures, etc.), with missing information
represented as unknown or None.
"""

from typing import Any, Optional

from vigil.schemas.opportunity import ExtractedFeatures, ClassificationFeatures, SkillFeatures
from vigil.schemas.opportunity import EligibilityRequirements, CompensationFeatures, QualityFeatures
from vigil.schemas.opportunity import SenderInformation, DeadlineFeatures

from vigil.features.classification import extract_classification
from vigil.features.skills import extract_skills
from vigil.features.eligibility import extract_eligibility
from vigil.features.compensation import extract_compensation
from vigil.features.quality import extract_quality
from vigil.features.sender import extract_sender
from vigil.features.deadline import extract_deadline


def extract_features(
    raw_email_data: Dict[str, Any],
    profile: Any = None,
) -> ExtractedFeatures:
    """
    Extract all features from a parsed email.

    This is the main entry point for the feature extraction layer. It takes
    the output of the email parser (raw_body, body_text, body_html, sender)
    and extracts all feature groups, returning a complete ExtractedFeatures
    schema instance.

    Args:
        raw_email_data: Dictionary from the parser containing:
            - "sender": str - sender email address/name
            - "body_text": str - plain-text body
            - "body_html": Optional[str] - HTML body
            - "body_text" and "body_html" from parse_email output
        profile: Optional user profile for context-dependent extraction.

    Returns:
        ExtractedFeatures: Complete set of extracted features, with missing
        information represented as None or appropriate defaults.

    Example:
        >>> from vigil.preprocessing.parser import parse_email
        >>> from vigil.features.extractor import extract_features
        >>>
        >>> raw_bytes = b"Subject: Internship\nFrom: xyz@startup.com\n\n..."
        >>> parsed = parse_email(raw_bytes)
        >>> features = extract_features(parsed)
    """
    # Initialize all feature extractors with safe defaults
    # We extract from the parsed email data fields

    sender = raw_email_data.get("sender", "")
    body_text = raw_email_data.get("body_text", "")
    body_html = raw_email_data.get("body_html")

    # --- Classification ---
    classification = extract_classification(
        email_text=body_text,
        raw_body=body_html or "",
    )

    # --- Skills ---
    skills = extract_skills(
        email_text=body_text,
        raw_body=body_html or "",
    )

    # --- Eligibility ---
    eligibility = extract_eligibility(
        email_text=body_text,
        raw_body=body_html or "",
    )

    # --- Compensation ---
    compensation = extract_compensation(
        email_text=body_text,
        raw_body=body_html or "",
    )

    # --- Quality ---
    quality = extract_quality(
        email_text=body_text,
        raw_body=body_html or "",
    )

    # --- Sender Information ---
    sender_info = extract_sender(
        sender=sender,
        body_text=body_text,
        body_html=body_html,
    )

    # --- Deadline ---
    deadline = extract_deadline(
        email_text=body_text,
        body_text=body_text,
        body_html=body_html,
    )

    # Log extraction summary (avoid logging full email contents)
    logger_detailed = __import__("vigil.utils.logging_config", fromlist=["get_logger"]).get_logger(
        __name__
    )
    logger_detailed.info(
        "Feature extraction complete: "
        "cat=%s org=%s skills=%d eligibility_cgpa=%s",
        classification.category,
        classification.organization,
        len(skills.required_skills),
        eligibility.min_cgpa,
    )

    # Return the complete ExtractedFeatures schema
    return ExtractedFeatures(
        classification=classification,
        skills=skills,
        eligibility=eligibility,
        compensation=compensation,
        quality=quality,
        sender=sender_info,
        deadline=deadline,
    )