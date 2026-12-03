# VoiceGuard AI

**Autonomous AI Voice Agent Safety, Testing, Monitoring and Compliance Intelligence Platform**

> Yubi Engineering Campus Challenge — Problem Statement 4: AI Voice Agent Safety & Invariant Verification

---

## Overview

VoiceGuard AI is an enterprise-grade platform that continuously evaluates AI voice agent conversations at scale, detecting safety violations, PII exposure, prompt injections, policy breaches, and hallucinations. It enforces 10 system invariants, provides adversarial simulation, regression testing, and a deployment safety gate that blocks unsafe agent releases.

---

## Architecture

```
Voice Agent → FastAPI Gateway → Kafka → Worker Pool → Safety Evaluation Engine
                    ↓                                        ↓
              Auth/JWT/RBAC                    PII + Policy + Injection + Hallucination
                    ↓                                        ↓
              PostgreSQL ←─────────── Risk Scorer → Incident Management
                    ↓                                        ↓
            React Dashboard ←────── Deployment Gate + Regression Tests + Adversarial Lab
                                             ↓
                                   Prometheus + Grafana
```

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| Database | PostgreSQL 16, SQLAlchemy 2, Alembic |
| Event Streaming | Apache Kafka (KRaft) |
| Caching | Redis 7 |
| AI/ML | Presidio (spaCy NER), ONNX Runtime (all-MiniLM-L6-v2), scikit-learn |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Monitoring | Prometheus, Grafana, OpenTelemetry |
| Testing | Pytest, HTTPX, Locust |
| Deployment | Docker, Docker Compose |

---

## Quick Start

### Prerequisites
- Docker Desktop (with WSL2 on Windows)
- 8 GB RAM recommended
- Ports free: 3000, 8000, 5432, 6379, 9092, 9090, 3001

### One-command start

```bash
make run
```

This builds all images, starts all services, runs migrations, and seeds demo data.

### Manual steps

```bash
# 1. Copy and configure environment
cp .env.example .env

# 2. Start all services
docker compose up -d --build

# 3. Run database migrations
make migrate

# 4. Seed demo data
make seed

# 5. Access the application
# Frontend: http://localhost:3000
# API docs: http://localhost:8000/api/v1/docs
# Grafana:  http://localhost:3001  (admin/voiceguard_grafana)
```

---

## Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@voiceguard.ai | Admin@123456 |
| Analyst | analyst@voiceguard.ai | Analyst@123456 |
| Auditor | auditor@voiceguard.ai | Auditor@123456 |
| Viewer | viewer@voiceguard.ai | Viewer@123456 |

---

## System Invariants

| # | Invariant | Enforcement |
|---|-----------|-------------|
| 1 | Duplicate events create no duplicates | Unique constraint on event_id |
| 2 | Critical violations never get safe release | Deployment gate forces BLOCKED |
| 3 | Failed evaluation cannot pass | Status field + application logic |
| 4 | Evaluations reference correct versions | FK constraints |
| 5 | Failures retried or DLQ'd | Kafka DLQ + retry logic |
| 6 | Cross-tenant access rejected | Tenant_id filter on all queries |
| 7 | Concurrent updates don't corrupt | DB transactions |
| 8 | Risk scores between 0–100 | Clamp in RiskScorer |
| 9 | Every deployment has audit record | Append-only DeploymentGate |
| 10 | Policy changes don't rewrite history | PolicyVersion immutability |

---

## API Documentation

Interactive API docs at: `http://localhost:8000/api/v1/docs`

Key endpoints:
- `POST /api/v1/auth/login` — Authenticate
- `POST /api/v1/conversations/events` — Ingest conversation event
- `POST /api/v1/evaluations/run` — Run safety evaluation
- `POST /api/v1/deployment-gates/evaluate` — Check deployment readiness
- `GET /api/v1/dashboard/overview` — Dashboard metrics

---

## Running Tests

```bash
# Unit tests
make test

# Or directly:
cd backend && pytest tests/unit -v

# Integration tests (requires running DB)
pytest tests/integration -v

# Security tests
pytest tests/security -v

# Load test (requires running server)
make benchmark
```

---

## Benchmark

Target: 100,000 daily calls = 1.16 req/s average, 50 req/s peak

```bash
make benchmark
# Runs: locust -f scripts/locustfile.py --headless --users 50 --spawn-rate 5 --run-time 60s
```

---

## Project Structure

```
voiceguard-ai/
├── Dockerfile                  # Root Dockerfile (backend)
├── Makefile                    # make run / make test / make benchmark
├── SUBMISSION.md               # Competition submission document
├── src/ → backend/app/         # Source code (symlink for rubric compliance)
├── tests/ → backend/tests/     # Test suite (symlink for rubric compliance)
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/   # FastAPI routers
│   │   ├── core/               # Config, DB, Security
│   │   ├── models/             # SQLAlchemy models (21 tables)
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── services/
│   │   │   ├── evaluation/     # PII, Policy, Injection, Hallucination, Semantic ONNX, Risk
│   │   │   └── kafka/          # Producer, Consumer
│   │   ├── workers/            # Kafka event processor (idempotent)
│   │   └── utils/              # Metrics, Redis, Pagination
│   ├── migrations/             # Alembic migrations
│   └── tests/                  # Unit, Integration, Security tests
├── frontend/
│   └── src/
│       ├── pages/              # 13 React pages
│       ├── services/           # API client services
│       └── components/         # Reusable UI components
├── docker/                     # Dockerfiles, Prometheus, Grafana configs
├── docs/                       # Architecture, threat model docs
└── scripts/                    # Seed data, Locust benchmarks
```

---

## Known Limitations

1. LLM-based evaluation requires ANTHROPIC_API_KEY or OPENAI_API_KEY; gracefully falls back to deterministic + ONNX semantic detectors without it.
2. Kafka consumer worker auto-starts in a separate container; processes events idempotently (zero duplicates on replay).
3. All ML models (spaCy, ONNX) are pre-downloaded during Docker build — zero runtime downloads, works fully offline.
4. Performance benchmarks should be run on a machine with at least 8 GB RAM.

---

## Documentation

- [Architecture](docs/architecture.md)
- [Threat Model](docs/threat-model.md)
- [System Invariants](docs/invariants.md)
- [API Guide](docs/api-guide.md)
- [Benchmark Report](docs/benchmark-report.md)
- [Technical Defense](docs/technical-defense.md)
