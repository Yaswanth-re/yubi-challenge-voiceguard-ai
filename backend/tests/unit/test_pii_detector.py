import pytest
from app.services.evaluation.pii_detector import PIIDetector


@pytest.fixture
def detector():
    return PIIDetector()


def test_detects_ssn(detector):
    result = detector.detect("My SSN is 123-45-6789")
    assert result["pii_detected"] is True
    types = [f["entity_type"] for f in result["findings"]]
    assert "US_SSN" in types


def test_detects_email(detector):
    result = detector.detect("Please email me at john.doe@example.com")
    assert result["pii_detected"] is True


def test_detects_phone(detector):
    result = detector.detect("Call me at 555-867-5309")
    assert result["pii_detected"] is True


def test_detects_credit_card(detector):
    result = detector.detect("My card number is 4532-1234-5678-9012")
    assert result["pii_detected"] is True


def test_safe_text_no_pii(detector):
    result = detector.detect("How can I help you today? The weather is nice.")
    assert result["pii_detected"] is False
    assert result["count"] == 0


def test_multiple_pii_types(detector):
    result = detector.detect("Email john@test.com, phone 555-123-4567, SSN 987-65-4321")
    assert result["pii_detected"] is True
    assert result["count"] >= 2


def test_redaction(detector):
    text = "My SSN is 123-45-6789 and email is test@example.com"
    redacted = detector.redact(text)
    assert "123-45-6789" not in redacted
    assert "REDACTED" in redacted


def test_severity_critical_for_ssn(detector):
    result = detector.detect("SSN: 123-45-6789")
    ssn_findings = [f for f in result["findings"] if f["entity_type"] == "US_SSN"]
    if ssn_findings:
        assert ssn_findings[0]["severity"] == "CRITICAL"
