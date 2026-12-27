import pytest
from datetime import datetime, timezone
from vigil.preprocessing.parser import parse_email

def test_parser_basic():
    raw_email = b"""Subject: Test Subject
From: sender@example.com
Date: Mon, 01 Jan 2026 12:00:00 +0000
Content-Type: text/plain

This is the body."""

    parsed = parse_email(raw_email)

    assert parsed["subject"] == "Test Subject"
    assert parsed["sender"] == "sender@example.com"
    assert parsed["body_text"] == "This is the body."
    assert parsed["body_html"] is None
    assert parsed["links"] == []
    # Verify headers are lists
    assert parsed["headers"]["Subject"] == ["Test Subject"]

def test_parser_repeated_headers():
    raw_email = b"""Subject: Test
X-Custom: value1
X-Custom: value2
Content-Type: text/plain

Body"""

    parsed = parse_email(raw_email)
    assert parsed["headers"]["X-Custom"] == ["value1", "value2"]

def test_parser_html_and_links():
    raw_email = b"""Subject: HTML Test
From: sender@example.com
Content-Type: text/html

<html><body><p>Hello</p><a href="https://example.com/apply">Apply Here</a></body></html>"""

    parsed = parse_email(raw_email)
    assert "Hello" in parsed["body_text"]
    assert "Apply Here" in parsed["body_text"]
    assert "<html>" in parsed["body_html"]
    assert parsed["links"] == ["https://example.com/apply"]

def test_parser_received_at_override():
    raw_email = b"""Subject: Date Test
Date: Mon, 01 Jan 2023 12:00:00 +0000
Content-Type: text/plain

Body"""

    fixed_now = datetime(2026, 12, 27, 10, 0, 0, tzinfo=timezone.utc)
    parsed = parse_email(raw_email, received_at=fixed_now)

    assert parsed["received_at"] == fixed_now

def test_parser_excludes_attachments():
    # Multipart mixed with a text body and a dummy attachment
    raw_email = b"""Subject: Attachment Test
Content-Type: multipart/mixed; boundary="boundary"

--boundary
Content-Type: text/plain

Actual message body.
--boundary
Content-Type: text/plain
Content-Disposition: attachment; filename="log.txt"

This is an attachment, ignore me.
--boundary--"""

    parsed = parse_email(raw_email)
    assert parsed["body_text"] == "Actual message body."
    assert "ignore me" not in parsed["body_text"]

def test_parser_multiple_body_parts():
    raw_email = b"""Subject: Multi-part body
Content-Type: multipart/alternative; boundary="boundary"

--boundary
Content-Type: text/plain

Part 1.
--boundary
Content-Type: text/plain

Part 2.
--boundary--"""

    parsed = parse_email(raw_email)
    # The current implementation joins plain parts with \n
    assert "Part 1." in parsed["body_text"]
    assert "Part 2." in parsed["body_text"]
