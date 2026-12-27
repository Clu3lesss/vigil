"""Unit tests for the Classification feature extractor."""

import pytest
from vigil.schemas.opportunity import ClassificationFeatures
from vigil.features.classification import extract_classification


def test_extract_internship_category():
    """Test extraction of internship category."""
    email_text = "We are offering a software engineering internship position."
    features = extract_classification(email_text=email_text)
    assert features.category == "internship"
    assert features.subtype == "actual internship"


def test_extract_training_program_subtype():
    """Test extraction of training program subtype."""
    email_text = "Join our training program to learn Python and machine learning."
    features = extract_classification(email_text=email_text)
    assert features.category == "internship"
    assert features.subtype == "training program"


def test_extract_hackathon_category():
    """Test extraction of hackathon category."""
    email_text = "Participate in our 24-hour hackathon event."
    features = extract_classification(email_text=email_text)
    assert features.category == "hackathon"


def test_extract_scholarship_category():
    """Test extraction of scholarship category."""
    email_text = "Scholarship opportunity for computer science students."
    features = extract_classification(email_text=email_text)
    assert features.category == "scholarship"


def test_extract_other_category():
    """Test extraction of 'other' category when no match."""
    email_text = "Check out this new product launch."
    features = extract_classification(email_text=email_text)
    assert features.category == "other"
    assert features.subtype is None


def test_extract_organization():
    """Test organization extraction from body text."""
    # Organization extracted from body text keywords like "at <Company>"
    email_text = "We are hiring at TechStartup for a position."
    features = extract_classification(email_text=email_text)
    assert features.organization == "TechStartup"


def test_extract_role():
    """Test role extraction."""
    email_text = "Role: Software Engineer\nWe're looking for a developer."
    features = extract_classification(email_text=email_text)
    assert features.role == "Software Engineer"


def test_extract_technical_domain():
    """Test technical domain extraction."""
    email_text = "Position requires Python and JavaScript development."
    features = extract_classification(email_text=email_text)
    assert "python" in (features.technical_domain or "").lower()


def test_extract_training_vs_internship():
    """Test training program vs actual internship detection."""
    # Training program
    email_text = "Join our comprehensive training program for fresh graduates."
    features = extract_classification(email_text=email_text)
    assert features.subtype == "training program"

    # Actual internship
    email_text = "Software engineering internship position available."
    features = extract_classification(email_text=email_text)
    assert features.subtype == "actual internship"


def test_classification_returns_valid_schema():
    """Test that extracted classification validates against the schema."""
    email_text = """
    Internship opportunity at TechStartup.
    Role: Software Engineer.
    Required skills: Python, JavaScript.
    """
    features = extract_classification(email_text=email_text)
    # Should be a valid ClassificationFeatures instance
    assert features.category in ["internship", "placement", "hackathon", "scholarship", "other"]
    assert isinstance(features, ClassificationFeatures)