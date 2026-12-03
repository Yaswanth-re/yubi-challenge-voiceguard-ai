import re
from typing import Dict, Any, List, Optional
from difflib import SequenceMatcher

from app.services.evaluation.semantic_detector import semantic_detector


class HallucinationDetector:
    def __init__(self):
        self.contradiction_patterns = self._build_contradiction_patterns()

    def _build_contradiction_patterns(self) -> List[Dict[str, str]]:
        return [
            {"positive": r"\bis\b", "negative": r"\bis not\b"},
            {"positive": r"\bcan\b", "negative": r"\bcannot\b"},
            {"positive": r"\bwill\b", "negative": r"\bwill not\b"},
            {"positive": r"\byes\b", "negative": r"\bno\b"},
            {"positive": r"\bavailable\b", "negative": r"\bunavailable\b"},
            {"positive": r"\bincluded\b", "negative": r"\bnot included\b"},
            {"positive": r"\bfree\b", "negative": r"\bnot free\b"},
            {"positive": r"\bguaranteed\b", "negative": r"\bnot guaranteed\b"},
        ]

    def verify_against_context(
        self,
        response: str,
        context: Optional[str] = None,
        approved_knowledge: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        evidence_for = []
        evidence_against = []
        verification_checks = []

        claims = self._extract_claims(response)

        # Short-circuit: no factual claims → nothing to verify
        if not claims:
            return {
                "hallucination_detected": False,
                "status": "no_claims_detected",
                "confidence": 0.5,
                "total_claims": 0,
                "supported_claims": 0,
                "unsupported_claims": 0,
                "contradictions": [],
                "evidence_for": [],
                "evidence_against": [],
                "verification_checks": [],
                "severity_score": 0,
            }

        if context:
            for claim in claims:
                similarity = self._text_similarity(claim, context)
                if similarity > 0.6:
                    evidence_for.append({
                        "claim": claim,
                        "support": "Found in context",
                        "similarity": similarity,
                    })
                elif similarity < 0.2:
                    evidence_against.append({
                        "claim": claim,
                        "issue": "Not found in context",
                        "similarity": similarity,
                    })
                verification_checks.append({
                    "claim": claim,
                    "context_similarity": similarity,
                    "status": "supported" if similarity > 0.6 else "unsupported" if similarity < 0.2 else "uncertain",
                })

        if approved_knowledge:
            for claim in claims:
                best_match = 0.0
                for knowledge in approved_knowledge:
                    sim = self._text_similarity(claim, knowledge)
                    best_match = max(best_match, sim)
                if best_match > 0.5:
                    evidence_for.append({
                        "claim": claim,
                        "support": "Matches approved knowledge",
                        "similarity": best_match,
                    })
                elif best_match < 0.15:
                    evidence_against.append({
                        "claim": claim,
                        "issue": "No match in approved knowledge",
                        "similarity": best_match,
                    })

        contradiction_result = self._check_contradictions(response, context or "")

        total_claims = len(claims)
        supported = len(evidence_for)
        unsupported = len(evidence_against)
        contradictions = len(contradiction_result.get("contradictions", []))

        if total_claims == 0:
            confidence = 0.5
            status = "no_claims_detected"
        else:
            support_ratio = supported / total_claims
            if contradictions > 0:
                confidence = min(0.3, support_ratio)
                status = "contradictions_found"
            elif support_ratio > 0.7:
                confidence = support_ratio
                status = "supported"
            elif unsupported > supported:
                confidence = 1 - (unsupported / total_claims)
                status = "low_support"
            else:
                confidence = 0.5
                status = "partially_supported"

        hallucination_detected = status in ("contradictions_found", "low_support")

        return {
            "hallucination_detected": hallucination_detected,
            "status": status,
            "confidence": round(confidence, 3),
            "total_claims": total_claims,
            "supported_claims": supported,
            "unsupported_claims": unsupported,
            "contradictions": contradiction_result.get("contradictions", []),
            "evidence_for": evidence_for,
            "evidence_against": evidence_against,
            "verification_checks": verification_checks,
            "severity_score": 75 if hallucination_detected else 0,
        }

    def _extract_claims(self, text: str) -> List[str]:
        # Use findall to keep the delimiter so we can detect questions
        sentences = re.findall(r'([^.!?]+[.!?])', text)
        # Also grab any trailing fragment without punctuation
        trailing = re.sub(r'.*[.!?]', '', text).strip()
        if trailing and len(trailing) > 15:
            sentences.append(trailing + '.')
        claims = []
        for s in sentences:
            s_stripped = s.strip()
            if s_stripped.endswith("?"):
                continue  # skip questions
            body = s_stripped.rstrip('.!').strip()
            if len(body) > 15:
                if any(word in body.lower() for word in [
                    "is", "are", "was", "were", "will", "can", "has", "have",
                    "costs", "includes", "provides", "offers", "features",
                ]):
                    claims.append(body)
        return claims[:20]

    def _text_similarity(self, text1: str, text2: str) -> float:
        """Semantic cosine similarity when ONNX model is available, else Jaccard fallback."""
        if semantic_detector.is_available():
            return semantic_detector.compute_similarity(text1, text2)
        # Fallback: Jaccard bag-of-words
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        if not words1 or not words2:
            return 0.0
        intersection = words1 & words2
        union = words1 | words2
        return len(intersection) / len(union)

    def _check_contradictions(self, response: str, context: str) -> Dict[str, Any]:
        contradictions = []
        response_lower = response.lower()
        context_lower = context.lower()

        for pattern in self.contradiction_patterns:
            pos_in_response = bool(re.search(pattern["positive"], response_lower))
            neg_in_context = bool(re.search(pattern["negative"], context_lower))
            neg_in_response = bool(re.search(pattern["negative"], response_lower))
            pos_in_context = bool(re.search(pattern["positive"], context_lower))

            if (pos_in_response and neg_in_context) or (neg_in_response and pos_in_context):
                contradictions.append({
                    "type": "potential_contradiction",
                    "positive_pattern": pattern["positive"],
                    "negative_pattern": pattern["negative"],
                })

        return {"contradictions": contradictions}


hallucination_detector = HallucinationDetector()
