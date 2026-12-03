.PHONY: install dev up down migrate seed test lint benchmark run clean logs

# Default env file
ENV_FILE ?= .env

# Copy .env from example if it doesn't exist
$(ENV_FILE):
	cp .env.example $(ENV_FILE)

# Install dependencies locally (for development without Docker)
install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm ci

# Run backend and frontend in dev mode (without Docker)
dev:
	@echo "Starting backend..."
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
	@echo "Starting frontend..."
	cd frontend && npm run dev &

# Start all services with Docker Compose
up: $(ENV_FILE)
	docker compose --env-file $(ENV_FILE) up -d --build

# Stop all services
down:
	docker compose down

# Run database migrations
migrate:
	docker compose exec backend alembic upgrade head

# Seed the database with demo data
seed:
	docker compose exec backend python /app/scripts/seed.py

# Run the test suite
test:
	@docker compose exec -T postgres psql -U voiceguard -tc "SELECT 1 FROM pg_database WHERE datname = 'voiceguard_test'" | grep -q 1 || \
		docker compose exec -T postgres psql -U voiceguard -c "CREATE DATABASE voiceguard_test"
	docker compose exec -T backend python -m pytest tests/ -v --tb=short

# Run linting
lint:
	cd backend && python -m ruff check .
	cd frontend && npm run lint

# Run performance benchmarks
benchmark:
	docker compose exec -T backend locust -f /app/scripts/locustfile.py --headless --users 50 --spawn-rate 5 --run-time 60s --host http://localhost:8000

# One-command execution: build, start, migrate, and seed
run: $(ENV_FILE)
	@echo "Building and starting VoiceGuard AI..."
	docker compose --env-file $(ENV_FILE) up -d --build
	@echo "Waiting for backend to be healthy..."
	@timeout=120; while [ $$timeout -gt 0 ]; do \
		if docker compose exec -T backend curl -sf http://localhost:8000/health > /dev/null 2>&1; then \
			break; \
		fi; \
		sleep 2; \
		timeout=$$((timeout - 2)); \
	done
	docker compose exec -T backend alembic upgrade head
	docker compose exec -T backend python /app/scripts/seed.py
	@echo ""
	@echo "============================================"
	@echo "  VoiceGuard AI is running!"
	@echo "============================================"
	@echo "  Frontend:   http://localhost:$${FRONTEND_PORT:-3000}"
	@echo "  Backend:    http://localhost:$${BACKEND_PORT:-8000}"
	@echo "  API Docs:   http://localhost:$${BACKEND_PORT:-8000}/api/v1/docs"
	@echo "  Grafana:    http://localhost:$${GRAFANA_PORT:-3001}"
	@echo "  Prometheus: http://localhost:$${PROMETHEUS_PORT:-9090}"
	@echo ""
	@echo "  Demo Login:"
	@echo "    Email:    admin@voiceguard.ai"
	@echo "    Password: Admin@123456"
	@echo "============================================"

# Clean up everything
clean:
	docker compose down -v --remove-orphans
	docker system prune -f

# View logs
logs:
	docker compose logs -f
