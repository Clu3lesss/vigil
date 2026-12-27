"""Unit tests for the Eligibility feature extractor."""

import pytest
from vigil.schemas.opportunity import EligibilityRequirements
from vigil.features.eligibility import extract_eligibility


def test_extract_degrees():
    """Test degree extraction from email text."""
    email_text = "B.Tech and M.S. required for this position."
    features = extract_eligibility(email_text=email_text)
    assert len(features.degrees) > 0


def test_extract_branches():
    """Test branch extraction from email text."""
    email_text = "Computer Science and Engineering degree required."
    features = extract_eligibility(email_text=email_text)
    assert len(features.branches) > 0


def test_extract_graduation_year():
    """Test graduation year extraction."""
    email_text = "Graduation year: 2025 required."
    features = extract_eligibility(email_text=email_text)
    assert features.graduation_batches == [2025]


def test_extract_academic_year():
    """Test academic year extraction."""
    email_text = "Current year: 3rd year student."
    features = extract_eligibility(email_text=email_text)
    assert features.academic_years == [3]


def test_extract_min_cgpa():
    """Test minimum CGPA extraction."""
    email_text = "Minimum CGPA: 8.0 required."
    features = extract_eligibility(email_text=email_text)
    assert features.min_cgpa == 8.0


def test_extract_experience():
    """Test experience requirement extraction."""
    email_text = "Minimum 2 years of experience required."
    features = extract_eligibility(email_text=email_text)
    assert features.min_experience_months == 24


def test_eligibility_returns_valid_schema():
    """Test that extracted eligibility validates against the schema."""
    email_text = """
    B.Tech in Computer Science required.
    Graduation year: 2025.
    Minimum CGPA: 8.0.
    2+ years experience required.
    """
    features = extract_eligibility(email_text=email_text)
    assert isinstance(features, EligibilityRequirements)
    assert len(features.degrees) > 0 or len(features.branches) > 0