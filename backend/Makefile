# Makefile for MARA Backend

.PHONY: help install lint format typecheck test test-unit test-integration test-e2e eval-offline eval-online migrate-up migrate-down clean

# Default target
help:
	@echo "Available targets:"
	@echo "  install         - Install dependencies with uv"
	@echo "  lint            - Run ruff linter"
	@echo "  format          - Format code with ruff"
	@echo "  typecheck       - Run mypy type checking"
	@echo "  test            - Run all tests"
	@echo "  test-unit       - Run unit tests only"
	@echo "  test-integration - Run integration tests"
	@echo "  test-e2e        - Run end-to-end tests"
	@echo "  eval-offline    - Run offline evaluation"
	@echo "  eval-online     - Run live evaluation"
	@echo "  migrate-up      - Run database migrations up"
	@echo "  migrate-down    - Run database migrations down"
	@echo "  clean           - Clean build artifacts"

# Install dependencies
install:
	uv sync --all-extras --dev

# Linting
lint:
	uv run ruff check .

# Formatting
format:
	uv run ruff format .

# Type checking
typecheck:
	uv run mypy app

# Testing
test:
	uv run pytest -v

test-unit:
	uv run pytest tests/unit -v

test-integration:
	uv run pytest tests/integration -v

test-e2e:
	uv run pytest tests/e2e -v

# Evaluation
eval-offline:
	uv run python -m app.evaluation --run-offline --question-limit 10 --depth standard

eval-online:
	uv run python -m app.evaluation --run-live --question-limit 5 --depth standard

# Database migrations
migrate-up:
	uv run alembic upgrade head

migrate-down:
	uv run alembic downgrade -1

migrate-create:
	uv run alembic revision --autogenerate -m "$(msg)"

# Clean
clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache __pycache__ .coverage htmlcov dist build *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

# Development server
dev:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production server
prod:
	uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

# Docker
docker-build:
	docker build -t mara-backend .

docker-run:
	docker run -p 8000:8000 --env-file .env mara-backend

# Database
db-shell:
	docker exec -it mara-postgres psql -U mara -d mara

db-backup:
	docker exec mara-postgres pg_dump -U mara mara > backup_$(date +%Y%m%d_%H%M%S).sql

db-restore:
	docker exec -i mara-postgres psql -U mara mara < $(file)

# Lint all
lint-all: lint typecheck

# Test all
test-all: test-unit test-integration

# CI pipeline
ci: lint-all test-all