BUS_DIR ?= $(HOME)/Downloads/event-bus (3)/event-bus
BUS_COMPOSE = docker compose -p event-bus \
	-f "$(BUS_DIR)/compose.yaml" -f "$(BUS_DIR)/compose.override.yaml"

.PHONY: help run test lint fmt check \
	bus-up bus-down bus-status bus-token bus-logs

help:  ## Show this help message
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "\033[36m%-14s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

run:  ## Start the task tracker on http://localhost:8080
	uv run uvicorn src.web.app:create_app --factory \
		--host 0.0.0.0 --port 8080

test:  ## Run the test suite
	uv run pytest -q

lint:  ## Check code with ruff
	uv run ruff check .

fmt:  ## Fix lint issues automatically
	uv run ruff check --fix .

check: lint test  ## Run lint and tests

bus-up:  ## Start the event bus (docker, dev mode with reload)
	$(BUS_COMPOSE) up -d --build

bus-down:  ## Stop the event bus
	$(BUS_COMPOSE) down

bus-status:  ## Event bus health check
	@curl -sf http://localhost:8000/health/ready && echo

bus-token:  ## Issue a fresh token for the kanban client
	@docker exec event-bus-web-1 \
		python -m backend.src.cli tokens issue kanban

bus-logs:  ## Tail event bus logs
	$(BUS_COMPOSE) logs -f web
