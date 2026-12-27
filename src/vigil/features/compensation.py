"""
Compensation feature extractor.

Extracts: minimum and maximum compensation, currency and payment frequency,
guaranteed vs performance-based stipend, and registration/training fees.
"""

import re
from typing import Optional, Literal

from vigil.schemas.opportunity import CompensationFeatures
from vigil.features.patterns import (
    COMPENSATION_CURRENCIES, STIPEND_KEYWORDS,
    REGISTRATION_FEE_KEYWORDS,
)

logger = __import__("vigil.utils.logging_config", fromlist=["get_logger"]).get_logger(__name__)


# ---------------------------------------------------------------------------
# Currency extraction
# ---------------------------------------------------------------------------
def _extract_currency(text: str) -> str:
    """
    Extract currency from the text.
    Defaults to 'INR' if no currency is found.
    """
    lowered = text.lower()

    for currency in COMPENSATION_CURRENCIES:
        # Match currency symbols/codes with word boundaries
        if currency in ("inr", "rs", "₹"):
            if any(w in lowered for w in ["rupee", "inr", "rs", "₹"]):
                return currency
        elif currency in ("usd", "$"):
            if "$" in text or "usd" in lowered or "$" in lowered:
                return currency
        elif currency in ("eur",):
            if "eur" in lowered or "€" in text:
                return currency
        elif currency in ("gbp", "£"):
            if "gbp" in lowered or "£" in text:
                return currency
        elif currency in ("cad", "aud", "jpy", "₩", "cny", "cn¥"):
            # Less common, only match if explicitly present
            if currency in lowered:
                return currency

    # Try to find currency symbol or code in text
    currency_patterns = [
        r"\$([a-zA-Z]*)",  # $ followed optional code
        r"₹",
        r"€",
        r"£",
        r"¥",
    ]
    for pat in currency_patterns:
        match = re.search(pat, text)
        if match:
            sym = match.group(0)
            sym_lower = sym.lower()
            if sym_lower in COMPENSATION_CURRENCIES:
                return sym_lower
            # Map common symbols
            sym_map = {"$": "usd", "€": "eur", "£": "gbp", "¥": "jpy"}
            return sym_map.get(sym_lower, "inr")

    logger.debug("No currency detected, defaulting to INR")
    return "inr"


# ---------------------------------------------------------------------------
# Amount extraction
# ---------------------------------------------------------------------------
def _extract_amounts(text: str) -> tuple:
    """
    Extract minimum and maximum compensation amounts from the text.
    Returns (min_amount: Optional[float], max_amount: Optional[float]).
    """
    lowered = text.lower()

    # Patterns for amounts with currency
    # Note: handle comma thousands separators (e.g., "20,000" -> 20000.0)
    amount_patterns = [
        r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(?:usd|\$|inr|rs|₹|eur|€|gbp|£)?",
        r"(\d+(?:\.\d+)?)\s*(?:usd|\$|inr|rs|₹|eur|€|gbp|£)?",
        r"(?:stipend|salary|amount|pay)\s*[:\s]+?\$?(\d+(?:\.\d+)?)",
        r"\$(\d+(?:\.\d+)?)",
        r"₹(\d+(?:\.\d+)?)",
    ]

    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    found_min = False
    found_max = False

    for pat in amount_patterns:
        for match in re.finditer(pat, text):
            try:
                # Remove commas from matched number before converting to float
                raw_val = match.group(1).replace(",", "")
                val = float(raw_val)
                # Filter reasonable ranges
                if val <= 0:
                    continue
                # Check if this is likely min or max based on context
                segment = match.group(0).lower()
                if any(kw in segment for kw in ["minimum", "min", "lowest", "starting"]):
                    if not found_min or val < (max_amount or float('inf')):
                        min_amount = val
                        found_min = True
                elif any(kw in segment for kw in ["maximum", "max", "highest", "up to"]):
                    if not found_max or val > (min_amount or float('-inf')):
                        max_amount = val
                        found_max = True
                elif not found_min:
                    # First reasonable amount found, assume min
                    if not found_min:
                        min_amount = val
                        found_min = True
                elif not found_max:
                    max_amount = val
                    found_max = True
            except ValueError:
                continue

    # Also try broader amount search if nothing found
    if not found_min or not found_max:
        broad_patterns = [
            r"\b(\d{2,5}(?:\.\d{1,2})?)\s*(?:per|/)?\s*(?:month|year|monthly|annually)?",
        ]
        for pat in broad_patterns:
            for match in re.finditer(pat, text):
                try:
                    val = float(match.group(1))
                    if 100 <= val <= 100000:  # Reasonable stipend range
                        segment = match.group(0).lower()
                        if not found_min:
                            min_amount = val
                            found_min = True
                        elif not found_max:
                            max_amount = val
                            found_max = True
                except ValueError:
                    continue

    logger.debug("Extracted amounts: min=%.2f, max=%.2f", min_amount or 0, max_amount or 0)
    return min_amount, max_amount


# ---------------------------------------------------------------------------
# Frequency extraction
# ---------------------------------------------------------------------------
def _extract_frequency(text: str) -> Optional[Literal["one-time", "monthly", "yearly"]]:
    """
    Extract payment frequency from the text.
    """
    lowered = text.lower()

    if any(kw in lowered for kw in ["one-time", "once", "single"]):
        return "one-time"
    if any(kw in lowered for kw in ["monthly", "per month", "each month"]):
        return "monthly"
    if any(kw in lowered for kw in ["yearly", "annually", "per year", "per annum"]):
        return "yearly"

    # Check for "per month" or "per year" patterns
    if re.search(r"\bper\s+month\b", lowered) or re.search(r"\bmonthly\b", lowered):
        return "monthly"
    if re.search(r"\bper\s+year\b", lowered) or re.search(r"\bannually\b", lowered):
        return "yearly"

    logger.debug("No frequency detected, returning None")
    return None


# ---------------------------------------------------------------------------
# Guaranteed vs performance-based
# ---------------------------------------------------------------------------
def _extract_guaranteed_status(text: str) -> Optional[bool]:
    """
    Determine if stipend is guaranteed vs performance-based.
    Returns True if guaranteed, False if performance-based, None if unclear.
    """
    lowered = text.lower()

    guaranteed_kw = {"guaranteed", "fixed", "locked-in", "assured"}
    performance_kw = {"performance-based", "performance tied", "performance bonus",
                      "commission", "earn-up", "earnout"}

    if any(kw in lowered for kw in guaranteed_kw):
        return True
    if any(kw in lowered for kw in performance_kw):
        return False

    logger.debug("Cannot determine guaranteed status, returning None")
    return None


# ---------------------------------------------------------------------------
# Fee extraction (registration/training/deposit)
# ---------------------------------------------------------------------------
def _extract_fees(text: str) -> tuple:
    """
    Extract registration fees, training fees, and deposits.
    Returns (registration_fees: Optional[float], training_fees: Optional[float], deposits: Optional[float]).
    """
    lowered = text.lower()
    reg_fees: Optional[float] = None
    train_fees: Optional[float] = None
    deposits: Optional[float] = None

    # Extract registration/application fees
    for pat in [
        r"(?:registration|application|processing)\s+fee\s*[:\s]+?�?(\d+(?:\.\d+)?)",
        r"(?:registration|application)\s+fee\s*[:\s]+?\$?(\d+(?:\.\d+)?)",
    ]:
        match = re.search(pat, lowered)
        if match:
            try:
                val = float(match.group(1))
                if val >= 0:
                    reg_fees = val
            except ValueError:
                pass

    # Extract training fees
    for pat in [
        r"(?:training)\s+fee\s*[:\s]+?�?(\d+(?:\.\d+)?)",
        r"(?:training)\s+fee\s*[:\s]+?\$?(\d+(?:\.\d+)?)",
    ]:
        match = re.search(pat, lowered)
        if match:
            try:
                val = float(match.group(1))
                if val >= 0:
                    train_fees = val
            except ValueError:
                pass

    # Extract deposits
    for pat in [
        r"(?:deposit|security)\s*[:\s]+?�?(\d+(?:\.\d+)?)",
        r"(?:refundable|caution)\s+deposit\s*[:\s]+?�?(\d+(?:\.\d+)?)",
    ]:
        match = re.search(pat, lowered)
        if match:
            try:
                val = float(match.group(1))
                if val >= 0:
                    deposits = val
            except ValueError:
                pass

    logger.debug("Extracted fees: reg=%.2f, train=%.2f, deposit=%.2f", reg_fees or 0, train_fees or 0, deposits or 0)
    return reg_fees, train_fees, deposits


# ---------------------------------------------------------------------------
# Main extraction function
# ---------------------------------------------------------------------------
def extract_compensation(
    email_text: str,
    raw_body: str = "",
) -> CompensationFeatures:
    """
    Extract compensation features from email text.

    Args:
        email_text: The main email body text.
        raw_body: Optional raw body for additional pattern matching.

    Returns:
        CompensationFeatures Pydantic instance.
    """
    combined = f"{email_text} {raw_body}"

    min_amount, max_amount = _extract_amounts(combined)
    currency = _extract_currency(combined)
    frequency = _extract_frequency(combined)
    is_guaranteed = _extract_guaranteed_status(combined)
    registration_fees, training_fees, deposits = _extract_fees(combined)

    logger.info(
        "Compensation extracted: min=%s, max=%s, currency=%s, "
        "frequency=%s, guaranteed=%s, reg_fees=%s, train_fees=%s, deposits=%s",
        min_amount or 0, max_amount or 0, currency, frequency, is_guaranteed,
        registration_fees or 0, training_fees or 0, deposits or 0,
    )

    # Validate range
    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        # Swap if min > max (shouldn't happen but handle gracefully)
        min_amount, max_amount = max_amount, min_amount

    return CompensationFeatures(
        type=_determine_comp_type(is_guaranteed, frequency),
        min_amount=min_amount,
        max_amount=max_amount,
        currency=currency,
        frequency=frequency,
        is_guaranteed=is_guaranteed,
        original_text=None,
        registration_fees=registration_fees,
        training_fees=training_fees,
        deposits=deposits,
    )


def _determine_comp_type(is_guaranteed: Optional[bool], frequency: Optional[Literal["one-time", "monthly", "yearly"]]) -> Optional[Literal["stipend", "salary", "prize", "other"]]:
    """Determine compensation type based on guaranteed status and frequency."""
    if is_guaranteed is True:
        return "stipend"
    if frequency == "one-time":
        return "prize"
    if frequency in ("monthly", "yearly") and is_guaranteed is not True:
        return "salary"
    return "other"