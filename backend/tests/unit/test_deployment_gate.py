"""
Tests for Deployment Safety Gate logic.
Verifies BLOCKED / REQUIRES_REVIEW / APPROVED decisions.
"""
import pytest


class TestDeploymentGateDecisions:
    """Test deployment gate decision logic without DB (pure logic tests)."""

    def _evaluate_gate(self, critical_violations=0, mandatory_passed=True,
                       regression_passed=True, coverage=90.0, min_coverage=80.0):
        """Reproduce the deployment gate decision logic from the endpoint."""
        if critical_violations > 0:
            return "BLOCKED"
        elif not mandatory_passed:
            return "BLOCKED"
        elif not regression_passed:
            return "REQUIRES_REVIEW"
        elif coverage < min_coverage:
            return "REQUIRES_REVIEW"
        else:
            return "APPROVED"

    def test_critical_violations_block_deployment(self):
        """INVARIANT: Critical violations must BLOCK deployment."""
        decision = self._evaluate_gate(critical_violations=3)
        assert decision == "BLOCKED"

    def test_critical_violations_block_even_with_passing_suites(self):
        decision = self._evaluate_gate(critical_violations=1, mandatory_passed=True,
                                       regression_passed=True, coverage=100.0)
        assert decision == "BLOCKED"

    def test_failed_mandatory_suites_block(self):
        decision = self._evaluate_gate(mandatory_passed=False)
        assert decision == "BLOCKED"

    def test_regression_requires_review(self):
        decision = self._evaluate_gate(regression_passed=False)
        assert decision == "REQUIRES_REVIEW"

    def test_low_coverage_requires_review(self):
        decision = self._evaluate_gate(coverage=50.0, min_coverage=80.0)
        assert decision == "REQUIRES_REVIEW"

    def test_all_conditions_met_approved(self):
        decision = self._evaluate_gate()
        assert decision == "APPROVED"

    def test_zero_coverage_with_no_min_approved(self):
        decision = self._evaluate_gate(coverage=0.0, min_coverage=0.0)
        assert decision == "APPROVED"

    def test_decision_enum_values(self):
        """All gate decisions must be one of three valid values."""
        for crit in [0, 1, 5]:
            for mand in [True, False]:
                for reg in [True, False]:
                    for cov in [0, 50, 100]:
                        d = self._evaluate_gate(crit, mand, reg, cov)
                        assert d in ("BLOCKED", "REQUIRES_REVIEW", "APPROVED")
