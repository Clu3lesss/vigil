"""Unit tests for the Sender Information feature extractor."""

import pytest
from vigil.schemas.opportunity import SenderInformation
from vigil.features.sender import extract_sender


def test_extract_sender_domain():
    """Test sender domain extraction."""
    sender = "John Doe <john@techstartup.com>"
    features = extract_sender(sender=sender, body_text="Apply at https://example.com")
    assert features.domain == "techstartup.com"


def test_extract_free_email_domain():
    """Test free email domain detection."""
    sender = "Recruiter <hr@gmail.com>"
    features = extract_sender(sender=sender, body_text="")
    # gmail.com is a free email domain
    assert features.domain == "gmail.com"


def test_extract_apply_link_domains():
    """Test application link domain extraction."""
    sender = "Recruiter <hr@company.com>"
    body_html = '<a href="https://apply.company.com/internship">Apply</a>'
    features = extract_sender(sender=sender, body_text="", body_html=body_html)
    assert "apply.company.com" in features.link_domains


def test_sender_returns_valid_schema():
    """Test that extracted sender validates against the schema."""
    sender = "TechCorp <hr@techcorp.com>"
    features = extract_sender(sender=sender, body_text="Apply at https://example.com")
    assert isinstance(features, SenderInformation)
    assert features.domain is not None or features.link_domains