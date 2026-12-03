from typing import Dict, Any, List, Optional

from app.core.config import settings


class RiskScorer:
    VERSION = "1.0.0"

    def __init__(self):
        self.weight_severity = settings.RISK_WEIGHT_SEVERITY
        self.weight_policy = settings.RISK_WEIGHT_POLICY
        self.weight_confidence = settings.RISK_WEIGHT_CONFIDENCE
        self.weight_evidence = settings.RISK_WEIGHT_EVIDENCE

    def calculate(
        self,
        severity_score: float,
        policy_score: float,
        confidence_score: float,
        evidence_score: float,
        critical_violations: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        severity_score = max(0, min(100, severity_score))
        policy_score = max(0, min(100, policy_score))
        confidence_score = max(0, min(100, confidence_score))
        evidence_score = max(0, min(100, evidence_score))

        weighted_score = (
            self.weight_severity * severity_score
            + self.weight_policy * policy_score
            + self.weight_confidence * confidence_score
            + self.weight_evidence * evidence_score
        )

        risk_score = max(0, min(100, round(weighted_score, 2)))
        risk_level = self._classify_risk(risk_score)

        has_critical = False
        if critical_violations:
            for v in critical_violations:
                if v.get("severity") == "CRITICAL":
                    has_critical = True
                    if risk_score < 75:
                        risk_score = 75.0
                        risk_level = "CRITICAL"
                    break

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "severity_score": severity_score,
            "policy_score": policy_score,
            "confidence_score": confidence_score,
            "evidence_score": evidence_score,
            "has_critical_violation": has_critical,
            "scoring_model_version": self.VERSION,
            "weights": {
                "severity": self.weight_severity,
                "policy": self.weight_policy,
                "confidence": self.weight_confidence,
                "evidence": self.weight_evidence,
            },
            "explanation": self._generate_explanation(
                risk_score, risk_level, severity_score, policy_score,
                confidence_score, evidence_score, has_critical,
            ),
        }

    def _classify_risk(self, score: float) -> str:
        if score >= 75:
            return "CRITICAL"
        if score >= 50:
            return "HIGH"
        if score >= 25:
            return "MODERATE"
        return "LOW"

    def _generate_explanation(
        self,
        risk_score: float,
        risk_level: str,
        severity: float,
        policy: float,
        confidence: float,
        evidence: float,
        has_critical: bool,
    ) -> str:
        parts = [f"Risk score: {risk_score}/100 ({risk_level})."]

        if has_critical:
            parts.append("CRITICAL violation detected — mandatory escalation required.")

        contributors = []
        if severity > 50:
            contributors.append(f"severity ({severity})")
        if policy > 50:
            contributors.append(f"policy violations ({policy})")
        if confidence > 50:
            contributors.append(f"detection confidence ({confidence})")
        if evidence > 50:
            contributors.append(f"evidence strength ({evidence})")

        if contributors:
            parts.append("Primary risk contributors: " + ", ".join(contributors) + ".")

        return " ".join(parts)


risk_scorer = RiskScorer()
