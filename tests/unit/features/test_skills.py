"""Unit tests for the Skills feature extractor."""

import pytest
from vigil.schemas.opportunity import SkillFeatures
from vigil.features.skills import extract_skills


def test_extract_programming_languages_python():
    """Test extraction of Python language."""
    email_text = "Position requires Python and Django experience."
    features = extract_skills(email_text=email_text)
    assert "python" in features.required_skills


def test_extract_programming_languages_javascript():
    """Test extraction of JavaScript language."""
    email_text = "We need JavaScript developers for the team."
    features = extract_skills(email_text=email_text)
    assert "javascript" in features.required_skills


def test_extract_frameworks():
    """Test extraction of frameworks."""
    email_text = "React and Node.js experience required."
    features = extract_skills(email_text=email_text)
    assert "react" in features.required_skills


def test_extract_required_and_preferred():
    """Test extraction of both required and preferred skills."""
    email_text = "Required: Python. Preferred: Docker, Kubernetes."
    features = extract_skills(email_text=email_text)
    assert "python" in features.required_skills
    assert "docker" in features.preferred_skills or "kubernetes" in features.preferred_skills


def test_extract_skills_from_body_html():
    """Test skill extraction from HTML body content."""
    email_text = "Python, Flask, and PostgreSQL are required."
    features = extract_skills(email_text=email_text)
    assert "python" in features.required_skills
    assert "flask" in features.required_skills


def test_skills_returns_valid_schema():
    """Test that extracted skills validate against the schema."""
    email_text = "We need Python developers with React and Docker experience."
    features = extract_skills(email_text=email_text)
    assert isinstance(features, SkillFeatures)
    assert len(features.required_skills) > 0 or len(features.preferred_skills) > 0