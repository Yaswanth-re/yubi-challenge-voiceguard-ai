# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Sirigiri Yaswanth Reddy

**Institution & Roll Identifier:** VIT | 23BDS0245

**GitHub Repository Link:** https://github.com/Yaswanth-re/yubi-challenge-voiceguard-ai

**Target Commit Hash:** 22e14da1bd50b282895a0439b6ecaa435b37ec1f

---

## 1. Problem Definition

AI voice agents at 100K+ daily calls face compounding safety risks: unauthorized financial advice, PII leakage, prompt injection, hallucinations, and policy breaches. This solution provides continuous validation with provable invariants, semantic ML detection, and a deployment gate blocking unsafe releases.

---

## 2. Solution Approach

VoiceGuard AI is a safety intelligence platform. Use case: a financial firm's AI voice agents are monitored in real-time. Every conversation event flows through Kafka into five detection layers, producing a deterministic risk score that gates deployment.

Pipeline: Event -> Kafka (KRaft) -> Idempotent Worker -> PII (Presidio NER + regex) -> Policy (regex + ONNX semantic) -> Injection (regex + ONNX semantic) -> Hallucination (ONNX cosine similarity) -> Risk Scorer (R = 0.35S + 0.25P + 0.20C + 0.20E, clamped [0,100]) -> Incident -> PostgreSQL -> Dashboard.

Key decision: deterministic critical violations always override LLM opinions — an LLM failure cannot produce falsely-safe results.

---

## 3. User Interface Design

Thirteen-page React dashboard: Overview (real-time metrics, risk distribution, violation trends), Live Monitoring (auto-refresh event feed), Adversarial Lab (8 attack categories), Deployment Gate (APPROVED/BLOCKED/REQUIRES_REVIEW with audit trail), Incident Center (OPEN->INVESTIGATING->RESOLVED workflow), Policy Management (versioned rules), Regression Testing.

---

## 4. System Architecture & ML Formulation

FastAPI backend, Kafka KRaft async streaming, PostgreSQL 16 (ACID invariants, JSONB metadata), Redis rate limiting (300 req/min/tenant), React 18 frontend.

ML: ONNX Runtime loads all-MiniLM-L6-v2 (90MB) at build time. Prototype banks encode 15 injection + 14 policy-violation phrases. Detection computes cosine similarity between input and prototype embeddings. Thresholds: injection HIGH>=0.72/LOW>=0.55; policy HIGH>=0.70/LOW>=0.52. Hallucination detection uses semantic cosine similarity replacing Jaccard bag-of-words. All CPU-only, deterministic, <50ms/call.

Risk: R = weighted sum, each input clamped [0,100]. Critical override: if CRITICAL violation and R<75, force R=75.

---

## 5. Invariants, Concurrency & Edge Conditions

Ten invariants: (1) Idempotent events via UNIQUE(event_id) + consumer duplicate check; (2) Critical violations force BLOCKED deployment; (3) Failed evaluations cannot pass; (4) Version traceability via FKs; (5) Dead-letter queue for failures; (6) Cross-tenant isolation via JWT tenant_id filter; (7) Append-only IncidentHistory with DB transactions; (8) Risk scores bounded [0,100]; (9) Immutable deployment audit trail; (10) Policy version immutability.

Concurrency: Kafka consumer commits only after DB transaction. Duplicate race conditions handled by unique constraint. Redis rate limiter uses atomic INCR+TTL.

---

## 6. Empirical Benchmarks

Hardware: Windows 11, Docker Desktop WSL2, 8GB RAM.

Startup: All 8 Docker containers healthy in ~35s cached / <3 min cold; 21 Alembic tables migrated, idempotent seeding verified.

Test Suite: 75/75 pytest tests passing in ~32s (unit, integration, RBAC/multi-tenant security, Kafka idempotency, deployment gate, graceful degradation, ONNX semantic adversarial).

Locust Load Test (50 users, 5/s spawn, 60s, live Docker stack): 8,634 requests, 0 failures (0.00%), 144.39 req/s sustained (~163 req/s post-ramp). Aggregated latency: p50=9ms, p95=20ms, p99=650ms (p99 driven by initial bcrypt auth ramp). Event ingestion (POST /conversations/events): 77.59 req/s combined (4,640 events/min, ~6.7M/day, 67x above 100K/day target); safe p50=11ms/p95=19ms, unsafe p50=9ms/p95=18ms. Read paths: GET /conversations p50=5ms/p95=11ms; GET /dashboard/overview p50=12ms/p95=23ms; GET /health p50=2ms/p95=4ms.

---

## 7. Trade-Offs & 10x Bottlenecks

At 1M daily: (1) Kafka partitions 10+, 10 worker replicas; (2) PostgreSQL partitioning by tenant+date; (3) Shared ONNX model server via gRPC.

Trade-offs: Monolithic over microservices (adequate at stated scale); deterministic+semantic over pure ML (100% recall on known patterns, ML generalizes to paraphrased attacks); synchronous workers over streaming (simpler transactions); ONNX CPU over GPU (zero hardware dependency, eliminates 2GB PyTorch).

---

## 8. AI Assistance Audit Log

Tools: Claude (architecture, code, debugging), GitHub Copilot (boilerplate).

Bug 1 — pytest-asyncio / asyncpg InterfaceError: Async tests shared event loops across fixtures, causing "connection is closed" errors on 13 integration tests. Root cause: default connection pooling held connections across loop boundaries. Fixed via NullPool + session-scoped fixture loop.

Bug 2 — Presidio PII false positives: Default un-scoped recognizers (PERSON, LOCATION, DATE_TIME) flagged benign text ("the weather is nice") as PII. Fixed by scoping entities to financial identifiers (SSN, credit card, PAN, Aadhaar, etc.), adding score_threshold=0.5, and caching a singleton AnalyzerEngine.

Bug 3 — DATABASE_URL_SYNC vs DATABASE_SYNC_URL env mismatch: docker-compose used wrong env var name. Workers silently fell back to localhost, causing evaluation failures. Fixed by aligning env var names.

Bug 4 — Missing package-lock.json breaking npm ci: Dockerfile.frontend used npm ci without lockfile present. Fixed with npm ci fallback to npm install, lockfile generated inside Docker build layer.
