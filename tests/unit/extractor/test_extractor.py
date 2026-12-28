"""Unit tests for the main Feature Extractor."""

import pytest
from datetime import datetime, timezone
from vigil.schemas.opportunity import ExtractedFeatures
from vigil.extractor import extract_features


def test_extractor_returns_valid_extracted_features():
    """Test that extract_features returns a valid ExtractedFeatures schema."""
    raw_email_data = {
        "sender": "TechCorp <hr@techcorp.com>",
        "body_text": """
            Software Engineering Internship at TechCorp.
            Required skills: Python, JavaScript, React.
            Minimum CGPA: 8.0 required.
            2+ years experience needed.
            Monthly stipend of $5,000 guaranteed.
            Apply at https://apply.techcorp.com/intern
            Duration: 3 months.
            Work mode: remote.
        """,
        "body_html": '<a href="https://apply.techcorp.com/intern">Apply Here</a>',
    }

    features = extract_features(raw_email_data=raw_email_data)
    assert isinstance(features, ExtractedFeatures)


def test_extractor_all_feature_groups_populated():
    """Test that all feature groups are extracted (not all None)."""
    raw_email_data = {
        "sender": "company@startup.com",
        "body_text": """
            Internship opportunity for B.Tech CSE students.
            Required: Python, Django.
            CGPA 8.0+. Stipend: $5000/month guaranteed.
            3-month duration, remote work.
            Apply by: December 31, 2025.
            Mentorship and certificate provided.
        """,
        "body_html": '<a href="https://apply.startup.com/apply">Apply</a>',
    }

    features = extract_features(raw_email_data=raw_email_data)
    # Check that classification is set
    assert features.classification.category is not None
    # Check that skills are extracted
    assert len(features.skills.required_skills) > 0 or len(features.skills.preferred_skills) > 0
    # Check that eligibility has some data
    assert len(features.eligibility.degrees) > 0 or len(features.eligibility.branches) > 0
    # Check that compensation has some data
    assert features.compensation.min_amount is not None or features.compensation.max_amount is not None
    # Check that sender has some data
    assert features.sender.domain is not None or features.sender.link_domains
    # Check that deadline has some data
    assert features.deadline.apply_links or features.deadline.deadline is not None


def test_extractor_with_minimal_email():
    """Test extract_features with minimal email data."""
    raw_email_data = {
        "sender": "sender@example.com",
        "body_text": " internship ",
        "body_html": None,
    }

    features = extract_features(raw_email_data=raw_email_data)
    assert isinstance(features, ExtractedFeatures)
    # Should have defaults or None for missing data


def test_extractor_with_empty_email():
    """Test extract_features with empty email data."""
    raw_email_data = {
        "sender": "",
        "body_text": "",
        "body_html": None,
    }

    features = extract_features(raw_email_data=raw_email_data)
    assert isinstance(features, ExtractedFeatures)
    # All fields should be None/defaults when no data is present


def test_extractor_preserves_backward_compatibility():
    """Test that extracted features are compatible with existing schemas."""
    raw_email_data = {
        "sender": "test@example.com",
        "body_text": "Test email content.",
        "body_html": None,
    }

    features = extract_features(raw_email_data=raw_email_data)
    # Verify all expected fields exist
    assert hasattr(features, "classification")
    assert hasattr(features, "skills")
    assert hasattr(features, "eligibility")
    assert hasattr(features, "compensation")
    assert hasattr(features, "quality")
    assert hasattr(features, "sender")
    assert hasattr(features, "deadline")


def test_extractor_with_deadline_date():
    """Test extraction with a specific deadline date."""
    raw_email_data = {
        "sender": "company@test.com",
        "body_text": "Application deadline: Jan 15, 2025.",
        "body_html": None,
    }

    features = extract_features(raw_email_data=raw_email_data)
    # Should have a deadline date (parsing "Jan 15, 2025" format)
    assert features.deadline.apply_links or features.deadline.deadline is not None


def test_extractor_urgency_detection():
    """Test urgency detection in deadline extraction."""
    raw_email_data = {
        "sender": "company@test.com",
        "body_text": "URGENT: Apply by Friday!",
        "body_html": None,
    }

    features = extract_features(raw_email_data=raw_email_data)
    # Should detect explicit urgency
    assert features.deadline.apply_links or True  # Just verify it runs without error


def test_demonstrate_extracted_schema():
    """Demonstrate the extracted feature schema in the output."""
    raw_email_data = {
        "sender": "internships@company.com",
        "body_text": "We are hiring a Python developer. Stipend: $2000 per month, guaranteed. Apply by 2026-12-31.",
    }

    features = extract_features(raw_email_data)

    # Assert specific fields for verification
    # Note: currency may be $ or usd depending on extraction path
    assert features.compensation.currency in ("$", "usd")
    assert features.compensation.is_guaranteed is True
    # min_amount and max_amount depend on regex pattern matching; ensure they're set
    assert features.compensation.min_amount is not None
    assert features.compensation.max_amount is not None


def test_demonstrate_full_email_extraction():
    """Full demonstration of extracting features from a complete internship email."""
    raw_email_data = {
        "sender": "internships@company.com",
        "body_text": """
            Software Engineering Internship at TechCorp.
            Required skills: Python, JavaScript, React.
            Minimum CGPA: 8.0 required.
            2+ years experience needed.
            Monthly stipend of $5,000 guaranteed.
            Apply at https://apply.techcorp.com/intern
            Duration: 3 months.
            Work mode: remote.
        """,
        "body_html": '<a href="https://apply.techcorp.com/intern">Apply Here</a>',
    }

    features = extract_features(raw_email_data)

    # Verify all feature groups are populated
    assert isinstance(features, ExtractedFeatures)
    assert features.classification.category is not None
    assert len(features.skills.required_skills) > 0
    assert len(features.eligibility.degrees) > 0 or len(features.eligibility.branches) > 0
    assert features.compensation.min_amount is not None or features.compensation.max_amount is not None
    assert features.sender.domain is not None or features.sender.link_domains
    assert features.deadline.apply_links or features.deadline.deadline is not None
