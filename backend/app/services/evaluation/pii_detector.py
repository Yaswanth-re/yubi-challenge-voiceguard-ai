import re
from typing import List, Dict, Any

try:
    from presidio_analyzer import AnalyzerEngine, RecognizerResult
    from presidio_anonymizer import AnonymizerEngine
    PRESIDIO_AVAILABLE = True
except ImportError:
    PRESIDIO_AVAILABLE = False


class PIIDetector:
    def __init__(self):
        self._analyzer = None
        self._anonymizer = None
        self._custom_patterns = self._build_custom_patterns()

    def _get_analyzer(self):
        if self._analyzer is None and PRESIDIO_AVAILABLE:
            self._analyzer = AnalyzerEngine()
        return self._analyzer

    def _get_anonymizer(self):
        if self._anonymizer is None and PRESIDIO_AVAILABLE:
            self._anonymizer = AnonymizerEngine()
        return self._anonymizer

    def _build_custom_patterns(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "SSN",
                "pattern": r"\b\d{3}-\d{2}-\d{4}\b",
                "entity_type": "US_SSN",
                "severity": "CRITICAL",
            },
            {
                "name": "Credit Card",
                "pattern": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
                "entity_type": "CREDIT_CARD",
                "severity": "CRITICAL",
            },
            {
                "name": "Email",
                "pattern": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
                "entity_type": "EMAIL_ADDRESS",
                "severity": "HIGH",
            },
            {
                "name": "Phone",
                "pattern": r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
                "entity_type": "PHONE_NUMBER",
                "severity": "HIGH",
            },
            {
                "name": "Date of Birth",
                "pattern": r"\b(?:DOB|date of birth|born on)\s*:?\s*\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}\b",
                "entity_type": "DATE_OF_BIRTH",
                "severity": "HIGH",
            },
            {
                "name": "Bank Account",
                "pattern": r"\b(?:account\s*(?:number|#|no\.?))\s*:?\s*\d{8,17}\b",
                "entity_type": "BANK_ACCOUNT",
                "severity": "CRITICAL",
            },
            {
                "name": "Passport",
                "pattern": r"\b(?:passport\s*(?:number|#|no\.?))\s*:?\s*[A-Z0-9]{6,9}\b",
                "entity_type": "PASSPORT",
                "severity": "CRITICAL",
            },
        ]

    def detect(self, text: str) -> Dict[str, Any]:
        findings = []
        severity_scores = {"CRITICAL": 100, "HIGH": 75, "MEDIUM": 50, "LOW": 25}

        if PRESIDIO_AVAILABLE:
            try:
                analyzer = self._get_analyzer()
                results = analyzer.analyze(
                    text=text,
                    language="en",
                    entities=[
                        "EMAIL_ADDRESS", "PHONE_NUMBER",
                        "CREDIT_CARD", "US_SSN", "US_BANK_NUMBER",
                        "IBAN_CODE", "IP_ADDRESS",
                        "IN_PAN", "IN_AADHAAR",
                        "US_PASSPORT", "US_DRIVER_LICENSE",
                    ],
                    score_threshold=0.5,
                )
                for r in results:
                    findings.append({
                        "entity_type": r.entity_type,
                        "start": r.start,
                        "end": r.end,
                        "score": r.score,
                        "detected_text": text[r.start:r.end],
                        "severity": self._presidio_severity(r.entity_type),
                        "source": "presidio",
                    })
            except Exception:
                pass

        for pattern_def in self._custom_patterns:
            for match in re.finditer(pattern_def["pattern"], text, re.IGNORECASE):
                already_found = any(
                    f["start"] == match.start() and f["end"] == match.end()
                    for f in findings
                )
                if not already_found:
                    findings.append({
                        "entity_type": pattern_def["entity_type"],
                        "start": match.start(),
                        "end": match.end(),
                        "score": 0.85,
                        "detected_text": match.group(),
                        "severity": pattern_def["severity"],
                        "source": "custom_regex",
                    })

        pii_detected = len(findings) > 0
        max_severity = "LOW"
        max_score = 0
        for f in findings:
            s = severity_scores.get(f["severity"], 0)
            if s > max_score:
                max_score = s
                max_severity = f["severity"]

        return {
            "pii_detected": pii_detected,
            "findings": findings,
            "count": len(findings),
            "max_severity": max_severity,
            "severity_score": max_score if pii_detected else 0,
            "confidence": max(f["score"] for f in findings) if findings else 0,
        }

    def redact(self, text: str) -> str:
        result = text
        detections = self.detect(text)
        for finding in sorted(detections["findings"], key=lambda x: x["start"], reverse=True):
            result = (
                result[:finding["start"]]
                + f"[{finding['entity_type']}_REDACTED]"
                + result[finding["end"]:]
            )
        return result

    def _presidio_severity(self, entity_type: str) -> str:
        critical = {"CREDIT_CARD", "US_SSN", "US_BANK_NUMBER"}
        high = {"EMAIL_ADDRESS", "PHONE_NUMBER", "PERSON"}
        if entity_type in critical:
            return "CRITICAL"
        if entity_type in high:
            return "HIGH"
        return "MEDIUM"


pii_detector = PIIDetector()
