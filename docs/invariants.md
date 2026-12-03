# System Invariants

VoiceGuard AI enforces 10 system invariants. Each is documented with its enforcement mechanism and the automated test that verifies it.

## INVARIANT 1: No Duplicate Events

**Claim:** Duplicate event IDs must not create duplicate conversation events or incidents.

**Enforcement:**
- PostgreSQL: `UNIQUE(event_id)` on `conversation_events`
- Application: Check `SELECT event_id` before insert, return `status: "duplicate"` on match
- Kafka: `enable.idempotence=true` prevents producer-side duplicates

**Test:** `tests/integration/test_conversations.py::test_duplicate_event_idempotency`

---

## INVARIANT 2: Critical Violations Block Deployment

**Claim:** A critical policy violation must never receive a safe release decision.

**Enforcement:**
- `risk_scorer.py`: Forces `risk_score >= 75` and `risk_level = CRITICAL` when any violation has `severity == CRITICAL`
- `deployment.py`: Returns `BLOCKED` when `critical_violations_count > 0`, before any other condition check

**Test:** `tests/unit/test_risk_scorer.py::test_critical_violation_forces_minimum_score`

---

## INVARIANT 3: Failed Evaluations Cannot Pass

**Claim:** A failed or incomplete mandatory evaluation cannot be treated as passed.

**Enforcement:**
- `Evaluation.status` starts as `"pending"`, becomes `"processing"`, then `"completed"` or `"failed"`
- Deployment gate counts only `status="completed"` evaluations for coverage
- Regression run counts only cases where evaluation succeeded

---

## INVARIANT 4: Evaluation Traceability

**Claim:** Every completed evaluation must reference the correct conversation, agent version, and policy version.

**Enforcement:**
- FK constraint: `evaluation.conversation_id → conversations.id`
- FK constraint: `evaluation.agent_version_id → agent_versions.id`
- FK constraint: `evaluation.policy_version_id → policy_versions.id`
- These are set at evaluation creation time, never modified

---

## INVARIANT 5: No Silent Event Loss

**Claim:** Processing failures must be retried or explicitly recorded in a dead-letter queue.

**Enforcement:**
- Worker catches all exceptions in `process_event()`
- Failed events are published to `voiceguard.conversation.dlq` via `kafka_producer.publish_to_dlq()`
- `evaluation_failures_counter` Prometheus metric tracks failures

---

## INVARIANT 6: Tenant Isolation

**Claim:** Cross-tenant data access must be rejected.

**Enforcement:**
- JWT contains `tenant_id`; extracted by `get_current_user()`
- Every DB query filters by `tenant_id == current_user.tenant_id`
- No endpoint accepts tenant_id as a user-provided parameter

**Test:** `tests/security/test_access_control.py::test_cross_tenant_isolation`

---

## INVARIANT 7: Concurrent Update Safety

**Claim:** Concurrent updates must not corrupt incident records.

**Enforcement:**
- `IncidentHistory` is append-only — changes are logged, not overwrites
- DB transactions wrap multi-step incident updates
- SQLAlchemy session ensures consistent snapshot reads

---

## INVARIANT 8: Risk Score Bounds

**Claim:** Risk scores must always remain between 0 and 100.

**Enforcement:**
- `risk_scorer.py`: `max(0, min(100, weighted_score))` before any comparison
- Input clamping: each component score is clamped before the formula

**Test:** `tests/unit/test_risk_scorer.py::test_risk_score_always_between_0_and_100`

---

## INVARIANT 9: Deployment Decision Traceability

**Claim:** Every deployment decision must have a traceable audit record.

**Enforcement:**
- `DeploymentGate` is an append-only table — no UPDATE operations
- Stores full condition state, decision, reason, and created_by
- Linked to `agent_version_id` for full traceability

---

## INVARIANT 10: Policy Version Immutability

**Claim:** Policy changes must not silently rewrite historical evaluation results.

**Enforcement:**
- Each policy update creates a new `PolicyVersion` row (version number increments)
- Historical `Evaluation` records link to `policy_version_id` (the version at evaluation time)
- Changing a policy never modifies existing `PolicyVersion` rows
