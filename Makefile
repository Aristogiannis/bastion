.PHONY: dev dev-build test test-unit test-integration test-e2e lint migrate seed clean help

COMPOSE := docker compose -f infrastructure/docker/docker-compose.yml
COMPOSE_DEV := $(COMPOSE) -f infrastructure/docker/docker-compose.dev.yml
COMPOSE_TEST := docker compose -f infrastructure/docker/docker-compose.test.yml
SERVICES := market-data portfolio analytics insight

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

dev: ## Start all services in development mode
	$(COMPOSE_DEV) up --build

dev-build: ## Build all Docker images
	$(COMPOSE) build

test: test-unit test-integration ## Run all tests

test-unit: ## Run unit tests for all services
	@for service in $(SERVICES); do \
		echo "\n=== Unit tests: $$service ==="; \
		cd services/$$service && python -m pytest tests/unit -v && cd ../..; \
	done

test-integration: ## Run integration tests (requires Docker services)
	$(COMPOSE_TEST) up -d postgres redis
	@sleep 3
	@for service in $(SERVICES); do \
		echo "\n=== Integration tests: $$service ==="; \
		cd services/$$service && python -m pytest tests/integration -v && cd ../..; \
	done
	$(COMPOSE_TEST) down

test-e2e: ## Run end-to-end tests (starts full stack)
	$(COMPOSE_TEST) up -d
	@sleep 10
	cd frontend && npx playwright test
	$(COMPOSE_TEST) down

lint: ## Lint all backend and frontend code
	@for service in $(SERVICES); do \
		echo "\n=== Linting: $$service ==="; \
		cd services/$$service && ruff check src/ && mypy src/ && cd ../..; \
	done
	cd frontend && npm run lint

format: ## Format all backend code
	@for service in $(SERVICES); do \
		cd services/$$service && ruff format src/ tests/ && cd ../..; \
	done

migrate: ## Run database migrations for all services
	@for service in $(SERVICES); do \
		echo "\n=== Migrating: $$service ==="; \
		cd services/$$service && alembic upgrade head && cd ../..; \
	done

seed: ## Seed demo data into all services
	python infrastructure/scripts/seed_data.py

clean: ## Stop and remove all containers, volumes, and networks
	$(COMPOSE) down -v --remove-orphans
	$(COMPOSE_TEST) down -v --remove-orphans 2>/dev/null || true
