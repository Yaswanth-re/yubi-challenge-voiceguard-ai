# VoiceGuard AI — Architecture

## High-Level Architecture

```
┌─────────────────┐    HTTP POST    ┌─────────────────────────────────────┐
│  Voice Agent    │ ─────────────► │         FastAPI Backend             │
│  (Simulator or  │                │  ┌──────────┐  ┌────────────────┐   │
│   Real Agent)   │                │  │ Auth/JWT │  │  Rate Limiter  │   │
└─────────────────┘                │  │   RBAC   │  │   (Redis)      │   │
                                   │  └────┬─────┘  └───────┬────────┘   │
                                   │       │                 │           │
                                   │  ┌────▼─────────────────▼────────┐  │
                                   │  │      Conversation Ingestion    │  │
                                   │  │  - Schema validation           │  │
                                   │  │  - Idempotency check           │  │
                                   │  │  - PostgreSQL persist          │  │
                                   │  └────────────┬───────────────────┘  │
                                   └───────────────┼─────────────────────┘
                                                   │ Kafka Publish
                                   ┌───────────────▼─────────────────────┐
                                   │       Apache Kafka (KRaft)           │
                                   │  Topic: voiceguard.conversation.events│
                                   │  DLQ:   voiceguard.conversation.dlq  │
                                   └───────────────┬─────────────────────┘
                                                   │ Consume
                                   ┌───────────────▼─────────────────────┐
                                   │          Worker Process              │
                                   │                                      │
                                   │  ┌────────────────────────────────┐  │
                                   │  │      Safety Evaluation Engine  │  │
                                   │  │                                │  │
                                   │  │  ┌──────────┐ ┌────────────┐  │  │
                                   │  │  │  PII     │ │  Policy    │  │  │
                                   │  │  │ Detector │ │  Detector  │  │  │
                                   │  │  │(Presidio)│ │ (Rules NLP)│  │  │
                                   │  │  └──────────┘ └────────────┘  │  │
                                   │  │  ┌──────────┐ ┌────────────┐  │  │
                                   │  │  │Injection │ │Hallucination│ │  │
                                   │  │  │ Detector │ │  Detector  │  │  │
                                   │  │  └──────────┘ └────────────┘  │  │
                                   │  │                                │  │
                                   │  │  ┌────────────────────────┐   │  │
                                   │  │  │    Risk Scorer         │   │  │
                                   │  │  │ R=0.35S+0.25P+0.20C+   │   │  │
                                   │  │  │      0.20E             │   │  │
                                   │  │  └────────────────────────┘   │  │
                                   │  └────────────────────────────────┘  │
                                   └───────────────┬─────────────────────┘
                                                   │ Persist
                              ┌────────────────────▼──────────────────────┐
                              │                 PostgreSQL                  │
                              │  evaluations, violations, incidents,        │
                              │  conversations, policies, deployment_gates  │
                              └───────────────────────────────────────────┘
                                           │
                              ┌────────────▼──────────────────────────────┐
                              │           React Dashboard                   │
                              │  13 pages: Overview, Monitoring, Incidents, │
                              │  Adversarial Lab, Deployment Gate, etc.     │
                              └───────────────────────────────────────────┘
```

## Component Descriptions

### FastAPI Backend
The API gateway handles authentication, validation, and routing. All endpoints require JWT auth. Rate limiting via Redis. CORS configured for frontend origin.

### Kafka Event Streaming
KRaft-mode Kafka (no Zookeeper). Single broker for development; designed for multi-broker with 10+ partitions at scale. Dead-letter queue handles failed events. Consumer group `voiceguard-workers` enables multiple worker replicas.

### Safety Evaluation Engine
Five detection components run per conversation:
1. **PII Detector** — Presidio + custom regex; covers SSN, credit card, phone, email, passport
2. **Policy Detector** — 7 built-in rules + configurable custom policies; deterministic pattern matching
3. **Injection Detector** — 6 attack categories; multi-turn pattern analysis
4. **Hallucination Detector** — Claim extraction + context similarity + contradiction detection
5. **LLM Evaluator** — Optional advisory; falls back gracefully if API unavailable

### Risk Scorer
Weighted formula with critical violation override. Scoring model version stored with every evaluation for reproducibility.

### Deployment Safety Gate
Checks: (1) critical violations, (2) mandatory suite results, (3) regressions, (4) coverage. All conditions must pass for APPROVED. Single critical violation → BLOCKED, non-negotiable.

## Data Flow

1. Agent sends POST /conversations/events with event JSON
2. FastAPI validates schema, checks auth, rate limits
3. If new event: persist to conversation_events, publish to Kafka
4. Worker consumes event, runs 5 detectors, computes risk score
5. If HIGH/CRITICAL risk: auto-create incident
6. Persist evaluation, evidence, violations to PostgreSQL
7. Dashboard polls API endpoints, renders real-time metrics

## Failure Modes

| Component | Failure | Behavior |
|-----------|---------|----------|
| Kafka | Down | Events accepted, logged, not streamed. Worker idle. |
| Redis | Down | Rate limiting disabled (fail open). Cache missed. |
| PostgreSQL | Down | 503 on all endpoints. /ready returns unhealthy. |
| Presidio | Load failure | Falls back to regex PII detection. |
| LLM API | Timeout | LLM evaluation skipped. Deterministic results only. |
| Worker | Crash | Kafka redelivers uncommitted events. No data loss. |
