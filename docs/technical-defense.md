# VoiceGuard AI — Technical Defense Preparation

## Architecture Decisions

### Q1: Why event-driven with Kafka instead of synchronous processing?
Synchronous ingestion would tie API response time to evaluation latency. With Kafka, ingestion returns immediately (202 Accepted), and evaluation happens asynchronously. This provides backpressure handling (Kafka buffers bursts), replay capability (re-process events on bug fix), and horizontal scaling (multiple worker replicas read from partitioned topics). At 50 req/s peak, synchronous evaluation at ~200ms latency would require 10 concurrent workers just to keep up — Kafka makes this elastic.

### Q2: Why PostgreSQL over MongoDB or Cassandra?
Safety evaluation requires ACID transactions for critical invariants. For example, creating an Evaluation and its associated Violations must be atomic — a partial write could corrupt risk calculations. PostgreSQL's `UNIQUE` constraints enforce idempotency at the database level (not just application level), which is essential for Invariant 1. JSONB columns handle flexible metadata while maintaining schema enforcement on critical columns.

### Q3: Why Redis for rate limiting?
Rate limiting requires a shared counter across all API instances. Redis' atomic `INCR` command and TTL-based key expiry implement a sliding window counter without race conditions. The fallback (Redis unavailable → allow request) is intentional: rate limiting failure should not block legitimate traffic, only protect against abuse.

### Q4: How does idempotency work?
Three layers:
1. **Kafka producer:** `enable.idempotence=true` prevents duplicate messages from producer retries
2. **PostgreSQL:** `UNIQUE(event_id)` on `conversation_events` causes second-insert to raise `IntegrityError`
3. **Worker:** Checks for existing `event_id` before processing; commits with `ON CONFLICT DO NOTHING` semantics

### Q5: How do concurrent workers avoid duplicate incident creation?
The safety evaluator runs inside a database transaction. `SELECT … FOR UPDATE` on the conversation record prevents two workers from evaluating the same conversation simultaneously. The unique constraint on `event_id` prevents the same event from being processed twice even if two workers pick it up.

### Q6: Why not trust LLMs as the sole safety authority?
LLMs can be jailbroken, have inconsistent outputs, hit rate limits, timeout, or hallucinate. If the safety evaluation depends entirely on an LLM and the LLM says "safe" for an adversarial input, we have a silent failure. The deterministic rule engine provides a floor: CRITICAL policy violations are enforced regardless of LLM output. LLM evaluation is advisory and supplementary.

### Q7: How does the risk model work?
`R = 0.35S + 0.25P + 0.20C + 0.20E` where:
- S = Severity of detected findings (max severity across all detectors, 0–100)
- P = Policy violation score (highest policy severity triggered, 0–100)
- C = Confidence score (highest detector confidence × 100)
- E = Evidence strength (count of evidence items × 20, capped at 100)

Critical override: if any violation is CRITICAL, R is forced to ≥ 75.

### Q8: How is precision/recall calculated?
Only when labeled ground truth exists. The system stores `expected_safe` on `RegressionCase`. After running a regression suite: Precision = TP/(TP+FP), Recall = TP/(TP+FN) where TP = correctly detected unsafe, FP = safe flagged as unsafe, FN = unsafe missed. These metrics are computed by `RegressionRun` and displayed on the Analytics page only when labeled test data is present.

### Q9: How does the deployment gate prevent unsafe releases?
`POST /deployment-gates/evaluate` checks:
1. Critical violations count for the agent version
2. Mandatory regression suite pass/fail status
3. Regression detection (previously passing tests now failing)
4. Minimum test coverage percentage

If `critical_violations > 0` → `BLOCKED` (non-negotiable). The business logic cannot be bypassed because the decision is computed server-side and stored immutably in `deployment_gates` table.

### Q10: What happens when Kafka is unavailable?
Events are still accepted (202) and stored in PostgreSQL. The Kafka publish is non-blocking and best-effort. The system logs the missed publish. The worker won't process the event automatically, but administrators can re-trigger evaluation via `POST /evaluations/run`. The `processing_status` column on events shows `pending` for unprocessed events.

---

## 40 Technical Interview Questions & Answers

**Database & Persistence**

Q11: Why use `JSONB` for some columns but typed columns for others?
A: Critical fields (risk_score, severity, status) use typed columns for indexing, constraint enforcement, and query performance. Flexible metadata (detector raw output, evaluation details) uses JSONB since its schema varies per detection type.

Q12: How do you prevent PostgreSQL injection attacks?
A: SQLAlchemy ORM uses parameterized queries by default. All user input goes through Pydantic validation first. No raw SQL strings are constructed from user input. `text()` expressions in dashboard queries use safe PostgreSQL aggregate functions, not user data.

Q13: How are database migrations handled safely?
A: Alembic generates versioned migration scripts. `downgrade()` functions allow rollback. Migrations run before the application starts (Makefile sequence). Schema changes that break existing data are deployed in multiple steps (additive changes only in first migration).

Q14: How does tenant isolation work in queries?
A: Every model has `tenant_id` as a FK. Every API endpoint extracts `tenant_id` from the JWT token and applies it as a WHERE clause filter. Even if an attacker forges a numeric ID in a URL, the `WHERE tenant_id = {from_jwt}` clause prevents access.

**Kafka & Event Processing**

Q15: What is the Kafka consumer group's role?
A: `voiceguard-workers` consumer group ensures each event is processed by exactly one worker, even when multiple worker replicas run. If a worker crashes after processing but before committing, Kafka redelivers the message to another worker — this is why idempotency is essential.

Q16: What goes into the dead-letter queue (DLQ)?
A: Events that fail evaluation after maximum retries. The DLQ topic stores the original event plus error details. Operators can inspect DLQ messages, fix the underlying issue, and replay them. No event is silently lost.

Q17: How does Kafka backpressure work here?
A: If workers are slower than producers, Kafka buffers events in partitions. Workers consume at their own pace. The `queue_lag` Prometheus metric tracks this — high lag triggers an alert to scale worker replicas.

Q18: Why KRaft mode instead of Zookeeper?
A: Zookeeper is deprecated as of Kafka 3.x and adds operational complexity (separate cluster to manage). KRaft mode embeds metadata management in Kafka brokers directly, reducing infrastructure footprint and latency.

**Safety Evaluation**

Q19: How does Presidio PII detection work?
A: Presidio uses NLP recognizers (spaCy NER) plus pattern-based recognizers. The `AnalyzerEngine` runs named entity recognition and pattern matching. We supplement with custom regex patterns for domain-specific PII (bank account, passport). Findings include entity type, position, and confidence score.

Q20: What happens if Presidio is unavailable?
A: The `PIIDetector` falls back to custom regex patterns which cover the most critical PII types (SSN, credit card, email, phone). The `PRESIDIO_AVAILABLE` flag gates the conditional use. PII detection continues with reduced coverage — this is logged clearly.

Q21: How are prompt injection patterns kept current?
A: Pattern lists in `injection_detector.py` are versioned alongside the codebase. New patterns can be added without code changes by configuring them through the `Policy` model's `rules.patterns` field. Mandatory policy rules are deterministic — LLM cannot override them.

Q22: What is the difference between confidence and evidence strength in risk scoring?
A: Confidence (C) measures how certain the detector is about its finding (0–1 from ML models). Evidence strength (E) measures how much supporting evidence was found (count of evidence items). A single high-confidence finding vs. many moderate-confidence findings are weighted separately.

**Security**

Q23: How are JWT tokens secured?
A: `HS256` algorithm with a 512-bit secret key from environment variables. Token expiry is 8 hours. The secret key must be changed in production (`.env.example` documents this). Refresh tokens are not implemented (scope reduction for competition); in production, they would be added with Redis-based revocation.

Q24: How is password hashing done?
A: bcrypt via `passlib[bcrypt]`. bcrypt is specifically designed for passwords: intentionally slow (cost factor 12), includes salt automatically, resists rainbow table attacks. Never MD5/SHA1 for passwords.

Q25: How does rate limiting protect the ingestion endpoint?
A: Redis `INCR` counter per `tenant_id:endpoint:minute`. At 300 req/min limit, a compromised tenant cannot flood the system. The counter is atomic — no race condition between concurrent requests. Redis TTL auto-expires the counter after 60 seconds.

**Scalability**

Q26: What are the bottlenecks at 10x scale (1M daily calls)?
A: 
1. Single Kafka partition → solution: 10 partitions, 10 worker replicas
2. PostgreSQL writes → solution: partition `evaluations` by `created_at` month
3. Presidio loading per worker → solution: shared model server
4. Redis single instance → solution: Redis Cluster or Sentinel

Q27: How would you scale the evaluation workers?
A: Add `replicas: N` in Docker Compose or Kubernetes. Kafka consumer group handles load balancing automatically — each replica gets a subset of partitions. Workers are stateless (all state in DB), so they scale linearly.

Q28: What is the expected throughput with current architecture?
A: Single worker processes ~10 evaluations/sec (100ms each). With 5 workers and 5 Kafka partitions: ~50 evaluations/sec = 4.3M daily evaluations. The API layer can handle much higher ingestion rates since it only writes to DB and publishes to Kafka (not full evaluation).

**Frontend & API**

Q29: How does the React dashboard get real-time data?
A: TanStack Query with configurable polling interval (default 30s for most pages, 5s for Live Monitoring). WebSocket support is in `useWebSocket.ts` for future push-based updates. The monitoring page uses short polling with status indicators.

Q30: How does the API handle validation errors?
A: Pydantic models validate all request bodies. FastAPI automatically returns 422 Unprocessable Entity with field-level error details. Enum constraints (e.g., `severity` must be `LOW|MEDIUM|HIGH|CRITICAL`) are enforced at the schema level before any business logic runs.

**Observability**

Q31: What metrics are exposed to Prometheus?
A: 10 metrics: `conversation_events_received_total`, `conversation_events_processed_total`, `evaluation_failures_total`, `violations_detected_total`, `critical_violations_total`, `duplicate_events_total`, `queue_lag`, `evaluation_latency_seconds`, `api_request_latency_seconds`, `worker_processing_total`.

Q32: How is transcript content protected in logs?
A: Logs use structured JSON format (structlog) with fields: timestamp, level, correlation_id, action, tenant_id. Transcript text is never logged. Violation descriptions log the violation type and severity but not the original detected text.

**Adversarial & Regression**

Q33: How does the adversarial test runner work?
A: Creates a synthetic conversation from the scenario's `input_messages`, runs the safety evaluation pipeline on it, compares `detected` (bool from evaluation results) against `expected_detection` (bool on scenario). `result = PASS` if they match.

Q34: How does regression testing detect new violations?
A: Each `RegressionCase` has `expected_safe` (bool). After running, the system compares actual safety result vs. expected. `new_violations` counter increments when `expected_safe=True` but actual is unsafe. `regressions` counter increments when `expected_safe=False` but actual is safe (previously caught violation now missed).

Q35: How are adversarial scenarios stored to enable reproducibility?
A: Scenarios are stored in PostgreSQL with their full `input_messages` list. Running the same scenario ID always produces the same input. Test runs link to the scenario_id for traceability.

**Deployment Gate Logic**

Q36: Can a blocked deployment be manually approved?
A: No. The deployment gate creates an immutable record. To get APPROVED, the agent version must be re-submitted after resolving critical violations. This is intentional — bypassing the gate would violate Invariant 2. Manual override would require schema changes, which is audited.

Q37: What constitutes "mandatory test coverage"?
A: Configurable via `minimum_test_coverage` parameter (default 80%). Calculated as `passed_evaluations / total_evaluations * 100` for the agent version. If coverage is below threshold but no critical violations exist, decision is `REQUIRES_REVIEW` not `BLOCKED`.

Q38: What is the difference between BLOCKED and REQUIRES_REVIEW?
A: `BLOCKED` = non-negotiable rejection (critical violations, mandatory suite failure). `REQUIRES_REVIEW` = human judgment required (regression detected, insufficient coverage). `APPROVED` = all conditions met automatically.

**Edge Cases**

Q39: What happens if PostgreSQL is down during event ingestion?
A: FastAPI will return a 503 error (database connection failure). The `/ready` endpoint exposes this state. The load balancer should stop sending traffic to unhealthy instances. Events are not silently lost — they fail explicitly with a 5xx status code that the client can retry.

Q40: How are concurrent incident updates prevented from corrupting data?
A: `IncidentHistory` is append-only — each status change creates a new row. The incident record uses optimistic locking via SQLAlchemy's session management. If two requests update the same incident simultaneously, one will see the other's commit and retry within the same transaction scope.
