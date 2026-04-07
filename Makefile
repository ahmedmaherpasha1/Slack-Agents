.PHONY: help build up down restart logs test test-unit test-e2e shell redis-cli clean

# Default target
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ---------------------------------------------------------------------------
# Docker
# ---------------------------------------------------------------------------
build: ## Build Docker image
	docker compose build

up: ## Start all services (app + Redis)
	docker compose up -d
	@echo "\n✅ Services started. ADK UI: http://localhost:8000"
	@echo "   Redis: localhost:6379"

down: ## Stop all services
	docker compose down

restart: ## Restart all services
	docker compose restart

logs: ## Tail logs from all services
	docker compose logs -f

logs-app: ## Tail logs from app only
	docker compose logs -f app

# ---------------------------------------------------------------------------
# Development
# ---------------------------------------------------------------------------
install: ## Install dependencies locally (with Redis support)
	pip install -e '.[redis,dev]'

test: test-unit ## Run all tests

test-unit: ## Run unit tests
	python -m pytest tests/test_pipeline.py -v

test-e2e: ## Run E2E test with real APIs (requires API keys)
	python tests/test_e2e.py e2e-make-$(shell date +%s)

lint: ## Run linter (ruff)
	@command -v ruff >/dev/null 2>&1 && ruff check marketing_manager/ tests/ || echo "ruff not installed — skipping"

format: ## Format code (ruff)
	@command -v ruff >/dev/null 2>&1 && ruff format marketing_manager/ tests/ || echo "ruff not installed — skipping"

# ---------------------------------------------------------------------------
# Docker utilities
# ---------------------------------------------------------------------------
shell: ## Open a shell in the running app container
	docker compose exec app bash

redis-cli: ## Open Redis CLI
	docker compose exec redis redis-cli

# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------
clean: ## Remove output files, caches, and build artifacts
	rm -rf output/ marketing_manager/output/*/
	rm -rf .pytest_cache __pycache__ marketing_manager/__pycache__
	rm -rf marketing_manager_agent.egg-info dist build
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

clean-all: clean down ## Clean everything including Docker volumes
	docker compose down -v
	docker rmi marketing-manager-app 2>/dev/null || true
