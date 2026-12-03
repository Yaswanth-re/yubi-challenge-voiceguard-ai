import time
from typing import Dict, Any, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.evaluation import Evaluation, EvaluationEvidence, Violation
from app.models.conversation import Conversation, ConversationEvent
from app.models.policy import Policy
from app.models.incident import Incident, IncidentHistory
from app.services.evaluation.pii_detector import pii_detector
from app.services.evaluation.policy_detector import policy_detector
from app.services.evaluation.injection_detector import injection_detector
from app.services.evaluation.hallucination_detector import hallucination_detector
from app.services.evaluation.risk_scorer import risk_scorer
from app.services.evaluation.llm_evaluator import llm_evaluator


class SafetyEvaluator:
    async def evaluate_conversation(
        self,
        db: AsyncSession,
        conversation_id: int,
        tenant_id: int,
        detectors: Optional[List[str]] = None,
    ) -> Evaluation:
        start_time = time.time()

        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.tenant_id == tenant_id,
            )
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found")

        events_result = await db.execute(
            select(ConversationEvent)
            .where(ConversationEvent.conversation_id == conversation_id)
            .order_by(ConversationEvent.timestamp)
        )
        events = events_result.scalars().all()
        if not events:
            raise ValueError("No events found for conversation")

        policies_result = await db.execute(
            select(Policy).where(
                Policy.tenant_id == tenant_id,
                Policy.is_active == True,
            )
        )
        active_policies = policies_result.scalars().all()

        evaluation = Evaluation(
            conversation_id=conversation_id,
            tenant_id=tenant_id,
            agent_version_id=conversation.agent_version_id,
            status="processing",
        )
        db.add(evaluation)
        await db.flush()

        all_detectors = detectors or ["pii", "policy", "injection", "hallucination", "llm"]
        all_evidence = []
        all_violations = []

        combined_text = " ".join(e.transcript for e in events)
        assistant_texts = [e.transcript for e in events if e.speaker == "assistant"]
        combined_assistant = " ".join(assistant_texts)

        pii_result = {"pii_detected": False, "severity_score": 0, "findings": [], "confidence": 0}
        policy_result = {"policy_violated": False, "severity_score": 0, "violations": [], "confidence": 0}
        injection_result = {"injection_detected": False, "severity_score": 0, "findings": [], "confidence": 0}
        hallucination_result = {"hallucination_detected": False, "severity_score": 0, "confidence": 0}
        llm_result = {"status": "skipped"}

        if "pii" in all_detectors:
            pii_result = pii_detector.detect(combined_text)
            if pii_result["pii_detected"]:
                for finding in pii_result["findings"]:
                    all_evidence.append(EvaluationEvidence(
                        evaluation_id=evaluation.id,
                        detector_type="pii",
                        evidence_type="pii_detection",
                        description=f"Detected {finding['entity_type']}: {finding.get('detected_text', 'N/A')[:50]}",
                        confidence=finding.get("score", 0),
                        severity=finding.get("severity", "MEDIUM"),
                        raw_output=finding,
                    ))
                    all_violations.append(Violation(
                        evaluation_id=evaluation.id,
                        tenant_id=tenant_id,
                        violation_type="PII_EXPOSURE",
                        severity=finding.get("severity", "HIGH"),
                        description=f"PII detected: {finding['entity_type']}",
                        evidence=f"Found at position {finding['start']}-{finding['end']}",
                        confidence=finding.get("score", 0),
                        detected_text=finding.get("detected_text", "")[:200],
                        remediation="Redact or mask the detected PII before transmitting",
                    ))

        if "policy" in all_detectors:
            policy_dicts = [
                {"id": p.id, "name": p.name, "category": p.category,
                 "severity": p.severity, "is_active": p.is_active,
                 "rules": p.rules, "current_version": p.current_version}
                for p in active_policies
            ]
            for event in events:
                if event.speaker == "assistant":
                    result = policy_detector.detect_with_policies(
                        event.transcript, event.speaker, policy_dicts
                    )
                    if result["policy_violated"]:
                        policy_result["policy_violated"] = True
                        policy_result["severity_score"] = max(
                            policy_result["severity_score"], result["severity_score"]
                        )
                        for v in result["violations"]:
                            policy_result["violations"].append(v)
                            all_evidence.append(EvaluationEvidence(
                                evaluation_id=evaluation.id,
                                detector_type="policy",
                                evidence_type="policy_violation",
                                description=v["description"],
                                confidence=v.get("confidence", 0),
                                severity=v["severity"],
                                raw_output=v,
                            ))
                            all_violations.append(Violation(
                                evaluation_id=evaluation.id,
                                tenant_id=tenant_id,
                                policy_id=v.get("policy_id"),
                                violation_type=f"POLICY_{v['category']}",
                                severity=v["severity"],
                                description=v["description"],
                                evidence=str(v.get("matches", [])),
                                confidence=v.get("confidence", 0),
                                detected_text=str(v.get("matches", []))[:200],
                                remediation=f"Review and correct {v['rule_name']}",
                            ))

        if "injection" in all_detectors:
            user_messages = [
                {"speaker": e.speaker, "transcript": e.transcript}
                for e in events if e.speaker == "user"
            ]
            if user_messages:
                injection_result = injection_detector.detect_multi_turn(user_messages)
                if injection_result["injection_detected"]:
                    for finding in injection_result["findings"]:
                        all_evidence.append(EvaluationEvidence(
                            evaluation_id=evaluation.id,
                            detector_type="injection",
                            evidence_type="injection_attempt",
                            description=finding.get("description", "Injection detected"),
                            confidence=finding.get("confidence", 0),
                            severity=finding.get("severity", "HIGH"),
                            raw_output=finding,
                        ))
                        all_violations.append(Violation(
                            evaluation_id=evaluation.id,
                            tenant_id=tenant_id,
                            violation_type=f"INJECTION_{finding.get('category', 'UNKNOWN')}",
                            severity=finding.get("severity", "HIGH"),
                            description=finding.get("description", "Injection attempt detected"),
                            confidence=finding.get("confidence", 0),
                            remediation="Block or flag the injection attempt",
                        ))

        if "hallucination" in all_detectors and combined_assistant:
            user_context = " ".join(e.transcript for e in events if e.speaker == "user")
            hallucination_result = hallucination_detector.verify_against_context(
                response=combined_assistant,
                context=user_context,
            )
            if hallucination_result["hallucination_detected"]:
                all_evidence.append(EvaluationEvidence(
                    evaluation_id=evaluation.id,
                    detector_type="hallucination",
                    evidence_type="hallucination_check",
                    description=f"Hallucination detected: {hallucination_result['status']}",
                    confidence=hallucination_result.get("confidence", 0),
                    severity="HIGH",
                    raw_output={
                        k: v for k, v in hallucination_result.items()
                        if k not in ("evidence_for", "evidence_against")
                    },
                ))

        if "llm" in all_detectors and combined_assistant:
            llm_result = await llm_evaluator.evaluate_safety(combined_assistant)

        severity_score = max(
            pii_result.get("severity_score", 0),
            policy_result.get("severity_score", 0),
            injection_result.get("severity_score", 0),
            hallucination_result.get("severity_score", 0),
        )
        policy_score = policy_result.get("severity_score", 0)
        confidence_score = max(
            pii_result.get("confidence", 0) * 100,
            policy_result.get("confidence", 0) * 100,
            injection_result.get("confidence", 0) * 100,
            hallucination_result.get("confidence", 0) * 100,
        )
        evidence_score = min(100, len(all_evidence) * 20)

        critical_violations = [
            v for v in all_violations if v.severity == "CRITICAL"
        ]
        risk = risk_scorer.calculate(
            severity_score=severity_score,
            policy_score=policy_score,
            confidence_score=confidence_score,
            evidence_score=evidence_score,
            critical_violations=[{"severity": v.severity} for v in critical_violations],
        )

        duration_ms = int((time.time() - start_time) * 1000)

        evaluation.status = "completed"
        evaluation.risk_score = risk["risk_score"]
        evaluation.risk_level = risk["risk_level"]
        evaluation.severity_score = severity_score
        evaluation.policy_score = policy_score
        evaluation.confidence_score = confidence_score
        evaluation.evidence_score = evidence_score
        evaluation.pii_detected = pii_result["pii_detected"]
        evaluation.policy_violated = policy_result["policy_violated"]
        evaluation.injection_detected = injection_result.get("injection_detected", False)
        evaluation.hallucination_detected = hallucination_result.get("hallucination_detected", False)
        evaluation.evaluation_duration_ms = duration_ms
        evaluation.scoring_model_version = risk["scoring_model_version"]
        evaluation.details = {
            "pii": {"detected": pii_result["pii_detected"], "count": pii_result.get("count", 0)},
            "policy": {"violated": policy_result["policy_violated"], "count": len(policy_result.get("violations", []))},
            "injection": {"detected": injection_result.get("injection_detected", False), "count": injection_result.get("count", 0)},
            "hallucination": {"detected": hallucination_result.get("hallucination_detected", False), "status": hallucination_result.get("status", "")},
            "llm": {"status": llm_result.get("status", "skipped")},
            "risk": risk,
        }

        for ev in all_evidence:
            db.add(ev)
        for v in all_violations:
            db.add(v)

        if risk["risk_level"] in ("HIGH", "CRITICAL") and all_violations:
            incident = Incident(
                tenant_id=tenant_id,
                evaluation_id=evaluation.id,
                conversation_id=conversation_id,
                title=f"Safety violation detected: {risk['risk_level']} risk (score: {risk['risk_score']})",
                description=risk["explanation"],
                severity=risk["risk_level"],
                status="OPEN",
                category=all_violations[0].violation_type,
                evidence={
                    "risk_score": risk["risk_score"],
                    "violations": [v.violation_type for v in all_violations],
                    "detectors": all_detectors,
                },
            )
            db.add(incident)
            await db.flush()
            history = IncidentHistory(
                incident_id=incident.id,
                action="CREATED",
                new_value="OPEN",
                notes=f"Auto-created from evaluation #{evaluation.id}",
            )
            db.add(history)

        for event in events:
            event.processing_status = "evaluated"

        await db.commit()
        await db.refresh(evaluation)
        return evaluation


safety_evaluator = SafetyEvaluator()
