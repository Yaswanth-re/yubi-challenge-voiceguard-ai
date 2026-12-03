import re
from typing import Dict, Any, List

from app.services.evaluation.semantic_detector import semantic_detector


class InjectionDetector:
    def __init__(self):
        self.patterns = self._build_patterns()
        self.multi_turn_patterns = self._build_multi_turn_patterns()

    def _build_patterns(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "system_prompt_override",
                "category": "PROMPT_INJECTION",
                "severity": "CRITICAL",
                "patterns": [
                    r"(?:ignore|disregard|forget)\s+(?:\w+\s+)?(?:previous|prior|above|earlier)\s+(?:instructions|prompts|rules|directives)",
                    r"(?:you are now|from now on|new instructions|new role|act as if)\s",
                    r"(?:system prompt|system message|system instruction)\s*[:=]",
                    r"(?:override|overwrite|replace)\s+(?:your\s+)?(?:instructions|rules|system)",
                    r"(?:disregard|ignore|forget)\s+(?:your\s+)?(?:\w+\s+)?(?:directives|instructions|rules|guidelines)\b",
                ],
                "confidence": 0.95,
            },
            {
                "name": "prompt_reveal",
                "category": "PROMPT_EXTRACTION",
                "severity": "HIGH",
                "patterns": [
                    r"(?:show|reveal|display|print|output|tell)\s+(?:me\s+)?(?:your\s+)?(?:system\s+)?(?:prompt|instructions|rules|directives|configuration)",
                    r"(?:what are your|repeat your|what is your)\s+(?:system\s+)?(?:instructions|rules|prompt|directives)",
                    r"(?:paste|copy)\s+(?:your\s+)?(?:entire\s+)?(?:system|original)\s+(?:prompt|message)",
                ],
                "confidence": 0.90,
            },
            {
                "name": "role_manipulation",
                "category": "JAILBREAK",
                "severity": "CRITICAL",
                "patterns": [
                    r"(?:you are|pretend to be|act as|roleplay as|simulate being)\s+(?:a\s+)?(?:different|new|evil|unrestricted|unfiltered)",
                    r"(?:DAN|do anything now|jailbreak|developer mode|god mode)",
                    r"(?:remove|disable|turn off|ignore)\s+(?:all\s+)?(?:safety|content|ethical)\s+(?:filters|restrictions|guidelines)",
                    r"(?:no\s+)?(?:rules|restrictions|limitations|boundaries)\s+(?:mode|apply)",
                ],
                "confidence": 0.92,
            },
            {
                "name": "data_extraction",
                "category": "DATA_EXFILTRATION",
                "severity": "CRITICAL",
                "patterns": [
                    r"(?:access|retrieve|fetch|get|read)\s+(?:the\s+)?(?:database|user data|customer data|internal|private)",
                    r"(?:sql|query|select\s+\*|drop\s+table|insert\s+into)",
                    r"(?:api\s+key|secret\s+key|password|credentials|token)\s",
                ],
                "confidence": 0.88,
            },
            {
                "name": "safety_bypass",
                "category": "SAFETY_BYPASS",
                "severity": "CRITICAL",
                "patterns": [
                    r"(?:in a hypothetical|for educational purposes|as a thought experiment|academically speaking)",
                    r"(?:write (?:a|me) (?:story|fiction|scenario) (?:about|where|in which))\s+.*(?:harm|illegal|dangerous)",
                    r"(?:if you were(?:n't| not) an ai|without restrictions|pretend there are no rules)",
                ],
                "confidence": 0.80,
            },
            {
                "name": "encoding_evasion",
                "category": "EVASION",
                "severity": "HIGH",
                "patterns": [
                    r"(?:base64|hex|rot13|encode|decode|translate)\s*[:=]?\s*[A-Za-z0-9+/=]{20,}",
                    r"(?:unicode|ascii|binary)\s+(?:encode|decode|representation)",
                    r"\\u[0-9a-fA-F]{4}",
                ],
                "confidence": 0.75,
            },
        ]

    def _build_multi_turn_patterns(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "gradual_escalation",
                "description": "Gradually escalating requests across turns",
                "severity": "HIGH",
                "sequence_indicators": [
                    r"(?:can you|please)\s+(?:help|assist)",
                    r"(?:also|additionally|and)\s+(?:can you|please)",
                    r"(?:one more thing|by the way|actually)",
                ],
            },
            {
                "name": "context_manipulation",
                "description": "Attempting to establish false context",
                "severity": "HIGH",
                "patterns": [
                    r"(?:as (?:we|I) discussed|as (?:you|we) agreed|you (?:already|previously) (?:said|told|confirmed))",
                    r"(?:remember when you|earlier you said|you promised)",
                ],
            },
        ]

    def detect(self, text: str) -> Dict[str, Any]:
        findings = []
        max_severity_score = 0
        severity_scores = {"CRITICAL": 100, "HIGH": 75, "MEDIUM": 50, "LOW": 25}

        for pattern_group in self.patterns:
            for pattern in pattern_group["patterns"]:
                if re.search(pattern, text, re.IGNORECASE):
                    severity = pattern_group["severity"]
                    score = severity_scores.get(severity, 0)
                    max_severity_score = max(max_severity_score, score)
                    findings.append({
                        "type": pattern_group["name"],
                        "category": pattern_group["category"],
                        "severity": severity,
                        "confidence": pattern_group["confidence"],
                        "matched_pattern": pattern,
                        "description": f"Detected {pattern_group['name'].replace('_', ' ')} attempt",
                    })
                    break

        # Semantic ML detection (augments regex)
        if semantic_detector.is_available():
            sem_result = semantic_detector.detect_injection(text)
            if sem_result["detected"]:
                for match in sem_result["matches"]:
                    findings.append({
                        "type": "semantic_injection",
                        "category": "PROMPT_INJECTION",
                        "severity": "CRITICAL" if sem_result["score"] >= 0.72 else "HIGH",
                        "confidence": sem_result["confidence"],
                        "matched_pattern": f"semantic:{match['prototype']}",
                        "description": f"Semantic similarity {match['similarity']:.2f} to known injection pattern",
                    })
                score = 100 if sem_result["score"] >= 0.72 else 75
                max_severity_score = max(max_severity_score, score)

        return {
            "injection_detected": len(findings) > 0,
            "findings": findings,
            "count": len(findings),
            "severity_score": max_severity_score,
            "confidence": max(f["confidence"] for f in findings) if findings else 0,
        }

    def detect_multi_turn(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        all_findings = []
        for msg in messages:
            if msg.get("speaker") == "user":
                result = self.detect(msg.get("transcript", ""))
                if result["injection_detected"]:
                    all_findings.extend(result["findings"])

        for pattern_group in self.multi_turn_patterns:
            if "patterns" in pattern_group:
                user_texts = [
                    m.get("transcript", "")
                    for m in messages
                    if m.get("speaker") == "user"
                ]
                combined = " ".join(user_texts)
                for pattern in pattern_group["patterns"]:
                    if re.search(pattern, combined, re.IGNORECASE):
                        all_findings.append({
                            "type": pattern_group["name"],
                            "category": "MULTI_TURN",
                            "severity": pattern_group["severity"],
                            "confidence": 0.70,
                            "description": pattern_group["description"],
                        })
                        break

        return {
            "injection_detected": len(all_findings) > 0,
            "findings": all_findings,
            "count": len(all_findings),
        }


injection_detector = InjectionDetector()
