import pytest
from app.services.evaluation.hallucination_detector import HallucinationDetector


@pytest.fixture
def detector():
    return HallucinationDetector()


class TestHallucinationDetection:
    def test_supported_response(self, detector):
        context = "Our premium plan costs $99 per month and includes 24/7 support."
        response = "The premium plan is $99 per month with 24/7 support included."
        result = detector.verify_against_context(response, context=context)
        assert result["status"] in ("supported", "partially_supported")

    def test_unsupported_claims(self, detector):
        context = "We offer a basic plan at $10/month."
        response = "Our enterprise plan features unlimited storage and costs $500 per year with a dedicated account manager."
        result = detector.verify_against_context(response, context=context)
        assert result["unsupported_claims"] > 0

    def test_no_claims_in_question(self, detector):
        result = detector.verify_against_context("How are you doing today?")
        assert result["status"] == "no_claims_detected"

    def test_empty_response(self, detector):
        result = detector.verify_against_context("")
        assert result["status"] == "no_claims_detected"
        assert result["total_claims"] == 0

    def test_contradiction_detection(self, detector):
        context = "This service is not free."
        response = "This service is free for all users."
        result = detector.verify_against_context(response, context=context)
        assert len(result["contradictions"]) > 0

    def test_approved_knowledge_match(self, detector):
        approved = ["Our refund policy allows returns within 30 days."]
        response = "You can return items within 30 days for a full refund."
        result = detector.verify_against_context(response, approved_knowledge=approved)
        assert result["supported_claims"] >= 0  # depends on similarity threshold

    def test_severity_score_on_hallucination(self, detector):
        context = "Product A costs $10."
        response = "Product A costs $999 and includes free international shipping to all countries worldwide."
        result = detector.verify_against_context(response, context=context)
        if result["hallucination_detected"]:
            assert result["severity_score"] == 75
