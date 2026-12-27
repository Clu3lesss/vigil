import email
import email.utils
from email import policy
from email.parser import BytesParser
from typing import Any, Dict, List, Optional, Tuple
from bs4 import BeautifulSoup
from datetime import datetime
from vigil.utils.logging_config import get_logger

logger = get_logger(__name__)

def parse_email(
    raw_bytes: bytes,
    received_at: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Parse a raw .eml byte stream into a structured dictionary.

    Args:
        raw_bytes: Raw MIME message bytes.
        received_at: Optional explicit receipt timestamp. When provided it
            overrides the Date header (which reflects the sender's
            declared message time) and is used as ``received_at``.

    Returns:
        {
            "subject": str,
            "sender": str,
            "received_at": datetime | None,
            "headers": Dict[str, List[str]],   # repeated headers preserved
            "body_text": str,                 # selected plain-text body
            "body_html": Optional[str],      # selected HTML body (or None)
            "links": List[str],              # extracted anchor hrefs
        }
    """
    msg = BytesParser(policy=policy.default).parsebytes(raw_bytes)

    subject = msg["subject"] or ""
    sender = msg["from"] or ""

    if received_at is None:
        received_at = _parse_received(msg.get("date"))

    headers = _extract_headers(msg)

    body_text, body_html = _extract_body(msg)

    links = _extract_links(body_html) if body_html else []

    # Log structural info only; subject/sender may contain private data.
    logger.debug(
        "Parsed email: body_text_len=%d, body_html_present=%s, links=%d",
        len(body_text),
        body_html is not None,
        len(links),
    )

    return {
        "subject": subject,
        "sender": sender,
        "received_at": received_at,
        "headers": headers,
        "body_text": body_text,
        "body_html": body_html,
        "links": links,
    }

def _extract_headers(msg: email.message.EmailMessage) -> Dict[str, List[str]]:
    """Return all headers, preserving repeated headers as lists."""
    headers: Dict[str, List[str]] = {}
    for key, value in msg.items():
        headers.setdefault(key, []).append(str(value))
    return headers

def _parse_received(date_str: Optional[str]) -> Optional[datetime]:
    if not date_str:
        return None
    try:
        return email.utils.parsedate_to_datetime(date_str)
    except Exception as exc:
        logger.warning("Failed to parse Received date '%s': %s", date_str, exc)
        return None

def _is_attachment(part: email.message.Message) -> bool:
    """Return True if the MIME part is an attachment (not the message body)."""
    try:
        disp = part.get_content_disposition()
    except Exception:
        disp = None
    if disp == "attachment":
        return True
    if disp == "inline" and (part.get_filename() or part.get("content-disposition", "").find("filename=") != -1):
        return True
    return False

def _part_text(part: email.message.Message) -> Optional[str]:
    """Safely extract the text content of a part; skip on failure."""
    try:
        content_type = part.get_content_type()
        if content_type not in ("text/plain", "text/html"):
            return None
        payload = part.get_content()
        if not isinstance(payload, str):
            return None
        return payload
    except Exception as exc:
        logger.warning("Failed to decode MIME part %s: %s", part.get("content-type"), exc)
        return None

def _extract_body(msg: email.message.EmailMessage) -> Tuple[str, Optional[str]]:
    """
    Select the actual message body parts, excluding attachments.

    Policy:
      - Collect all non-attachment text/plain parts into body_text.
      - Collect all non-attachment text/html parts into body_html.
      - If there is no plain-text part, strip tags from the HTML part
        to produce a textual fallback for body_text.
    """
    plain_parts: List[str] = []
    html_parts: List[str] = []

    for part in msg.walk():
        if _is_attachment(part):
            continue
        ctype = part.get_content_type()
        payload = _part_text(part)
        if payload is None:
            continue
        if ctype == "text/plain":
            plain_parts.append(payload)
        elif ctype == "text/html":
            html_parts.append(payload)

    body_text = "\n".join(plain_parts).strip()
    body_html: Optional[str] = None
    if html_parts:
        body_html = "\n".join(html_parts)

    if not body_text and body_html is not None:
        # Fallback: strip HTML tags
        soup = BeautifulSoup(body_html, "html.parser")
        body_text = soup.get_text(separator="\n").strip()

    return body_text, body_html

def _extract_links(body_html: Optional[str]) -> List[str]:
    """Extract anchor href attributes from HTML."""
    if not body_html:
        return []
    soup = BeautifulSoup(body_html, "html.parser")
    links = []
    for a in soup.find_all("a", href=True):
        href = a.get("href")
        if href:
            links.append(href)
    return links
