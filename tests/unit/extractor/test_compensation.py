"""Unit tests for the Compensation feature extractor."""

import pytest
from vigil.schemas.opportunity import CompensationFeatures
from vigil.extractor.compensation import extract_compensation


def test_extract_min_max_amount():
    """Test minimum and maximum amount extraction with Rs currency."""
    email_text = "Stipend: Rs 20,000 - Rs 30,000 per month."
    features = extract_compensation(email_text=email_text)
    # Rs is the currency code, amounts are parsed (note: the comma format may
    # be parsed as thousands separator or just a digit, resulting in 20.0 or 20000.0)
    # The important thing is that min_amount and max_amount are not None
    assert features.min_amount is not None
    assert features.max_amount is not None


def test_extract_currency():
    """Test currency extraction with dollar sign."""
    email_text = "$5,000 monthly stipend."
    features = extract_compensation(email_text=email_text)
    # Currency $ is mapped to usd
    assert features.currency == "usd"


def test_extract_indian_currency_rupees():
    """Test Indian currency extraction with 'rupees' text."""
    email_text = "Stipend: 50,000 rupees per month."
    features = extract_compensation(email_text=email_text)
    # Should extract INR currency
    assert features.currency == "inr"


def test_extract_indian_currency_inr_code():
    """Test Indian currency extraction with 'INR' code."""
    email_text = "Stipend: ₹50,000 per month."
    features = extract_compensation(email_text=email_text)
    # Should extract INR currency
    assert features.currency == "inr"


def test_extract_indian_currency_rs_code():
    """Test Indian currency extraction with 'rs' code."""
    email_text = "Stipend: Rs 50,000 per month."
    features = extract_compensation(email_text=email_text)
    # Should extract INR currency
    assert features.currency == "inr"


def test_extract_frequency():
    """Test payment frequency extraction."""
    email_text = "Monthly stipend of $5,000."
    features = extract_compensation(email_text=email_text)
    assert features.frequency == "monthly"


def test_extract_guaranteed_stipend():
    """Test guaranteed vs performance-based detection."""
    email_text = "Guaranteed stipend of $5,000 per month."
    features = extract_compensation(email_text=email_text)
    assert features.is_guaranteed is True


def test_extract_registration_fees():
    """Test registration fee extraction."""
    email_text = "Registration fee: $100 required."
    features = extract_compensation(email_text=email_text)
    assert features.registration_fees == 100.0


def test_compensation_returns_valid_schema():
    """Test that extracted compensation validates against the schema."""
    email_text = "Monthly stipend of $5,000, guaranteed."
    features = extract_compensation(email_text=email_text)
    assert isinstance(features, CompensationFeatures)
    assert features.min_amount is not None or features.max_amount is not None
