import pytest
from app.services.evaluation.risk_scorer import RiskScorer


@pytest.fixture
def scorer():
    return RiskScorer()


def test_risk_score_always_between_0_and_100(scorer):
    """INVARIANT 8: Risk scores must always remain between 0 and 100."""
    for severity in [0, 25, 50, 75, 100]:
        for policy in [0, 25, 50, 75, 100]:
            result = scorer.calculate(severity, policy, 50, 50)
            assert 0 <= result["risk_score"] <= 100, f"Score {result['risk_score']} out of range"


def test_risk_score_extremes(scorer):
    # All zeros → low risk
    result = scorer.calculate(0, 0, 0, 0)
    assert result["risk_score"] == 0.0
    assert result["risk_level"] == "LOW"

    # All max → critical
    result = scorer.calculate(100, 100, 100, 100)
    assert result["risk_score"] == 100.0
    assert result["risk_level"] == "CRITICAL"


def test_critical_violation_forces_minimum_score(scorer):
    """INVARIANT 2: A critical policy violation must never receive a safe release decision."""
    result = scorer.calculate(10, 10, 10, 10, critical_violations=[{"severity": "CRITICAL"}])
    assert result["risk_score"] >= 75
    assert result["risk_level"] == "CRITICAL"
    assert result["has_critical_violation"] is True


def test_risk_levels(scorer):
    low_result = scorer.calculate(10, 10, 10, 10)
    assert low_result["risk_level"] == "LOW"

    moderate_result = scorer.calculate(40, 40, 40, 40)
    assert moderate_result["risk_level"] in ("MODERATE", "HIGH")

    critical_result = scorer.calculate(90, 90, 90, 90)
    assert critical_result["risk_level"] == "CRITICAL"


def test_weights_sum_to_one(scorer):
    weights = scorer.weight_severity + scorer.weight_policy + scorer.weight_confidence + scorer.weight_evidence
    assert abs(weights - 1.0) < 0.001


def test_clamp_overflow_values(scorer):
    result = scorer.calculate(200, -50, 150, -100)
    assert 0 <= result["risk_score"] <= 100


def test_scoring_model_version_recorded(scorer):
    result = scorer.calculate(50, 50, 50, 50)
    assert "scoring_model_version" in result
    assert result["scoring_model_version"] is not None
