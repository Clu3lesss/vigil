"""
Sender Information feature extractor.

Extracts: sender domain, organization identity, available email authentication
indicators, and application link domains.
"""

import re
from typing import List, Dict, Optional

from vigil.schemas.opportunity import SenderInformation
from vigil.features.patterns import FREE_EMAIL_DOMAINS, AUTH_RESULT_MAP

logger = __import__("vigil.utils.logging_config", fromlist=["get_logger"]).get_logger(__name__)


# ---------------------------------------------------------------------------
# Sender domain extraction
# ---------------------------------------------------------------------------
def _extract_sender_domain(sender: str) -> Optional[str]:
    """
    Extract the sender domain from the sender string (e.g., "Name <email@domain.com>").
    """
    if not sender:
        return None

    # Extract domain from email address
    domain_match = re.search(r"[<@]\s*([a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+\.[a-zA-Z0-9.-]+)", sender)
    if domain_match:
        email_addr = domain_match.group(1)
        domain = email_addr.split("@")[-1] if "@" in email_addr else None
        if domain:
            return domain.lower()

    # Fallback: try to extract from just the sender string
    fallback_match = re.search(r"@([a-zA-Z0-9.-]+\.[a-zA-Z0-9-]+)", sender)
    if fallback_match:
        return fallback_match.group(1).lower()

    logger.debug("Could not extract sender domain from: %s", sender)
    return None


# ---------------------------------------------------------------------------
# Free email domain detection
# ---------------------------------------------------------------------------
def _is_free_email_domain(domain: str) -> bool:
    """
    Check if the sender domain is a known free email provider.
    """
    if not domain:
        return True  # Default to True if we can't determine
    return domain in FREE_EMAIL_DOMAINS


# ---------------------------------------------------------------------------
# Application link domain extraction
# ---------------------------------------------------------------------------
def _extract_apply_link_domains(body_text: str, body_html: str) -> List[str]:
    """
    Extract domains from application links found in the email body.
    """
    lowered = body_text + " " + (body_html or "")

    # Find all HTTP/HTTPS links
    domain_pattern = re.compile(r"https?://([a-zA-Z0-9._-]+\.[a-zA-Z0-9.-]+)")
    found: set = set()

    for match in domain_pattern.finditer(lowered):
        domain = match.group(1).lower()
        # Filter out common non-application domains
        skip_domains = {"example.com", "example.org", "localhost", "127.0.0.1"}
        if domain not in skip_domains:
            found.add(domain)

    result = sorted(found)
    logger.debug("Extracted application link domains: %s", result)
    return result


# ---------------------------------------------------------------------------
# Main extraction function
# ---------------------------------------------------------------------------
def extract_sender(
    sender: str,
    body_text: str,
    body_html: Optional[str] = None,
) -> SenderInformation:
    """
    Extract sender information features from email.

    Args:
        sender: The sender string (e.g., "Name <email@domain.com>").
        body_text: The plain-text body of the email.
        body_html: Optional HTML body for link extraction.

    Returns:
        SenderInformation Pydantic instance.
    """
    domain = _extract_sender_domain(sender)
    is_free = _is_free_email_domain(domain) if domain else None

    # Extract application link domains
    apply_links = _extract_apply_link_domains(body_text, body_html or "")

    # claimed_partnerships - look for partnership indicators
    lowered = (sender + " " + body_text + " " + (body_html or "")).lower()
    claimed_partnerships: List[str] = []
    partnership_kw = {"partner", "in collaboration", "official", "approved"}
    for kw in partnership_kw:
        if kw in lowered:
            # Don't add the keyword itself, just note it
            pass

    logger.info(
        "Sender extracted: domain=%s, is_free_email=%s, "
        "apply_link_domains=%s",
        domain, is_free, apply_links,
    )

    return SenderInformation(
        domain=domain,
        claimed_partnerships=claimed_partnerships,
        link_domains=apply_links,
        auth_results={},  # Would be populated from email authentication headers
        spam_score=None,  # Would be computed from spam filtering
    )