.PHONY: build test lint db-up db-down run-backend run-gateway run-ai run-notifications run-frontend help

help:
	@echo "=========================================================================="
	@echo "                     SkylineIQ Enterprise Platform Makefile               "
	@echo "=========================================================================="
	@echo "Available commands:"
	@echo "  make build             - Build all microservice Docker containers locally"
	@echo "  make test              - Execute integration and unit test suite"
	@echo "  make lint              - Lint the python application code using flake8"
	@echo "  make db-up             - Launch backing databases (Postgres, Redis, Kafka, ES)"
	@echo "  make db-down           - Shut down local backing databases"
	@echo "  make run-backend       - Run FastAPI main REST gateway locally"
	@echo "  make run-gateway       - Run WebSocket telemetry distributor locally"
	@echo "  make run-ai            - Run standalone AI scoring microservice locally"
	@echo "  make run-notifications - Run outbound notifications alerts daemon locally"
	@echo "  make run-frontend      - Start Next.js client development server"
	@echo "=========================================================================="

build:
	@echo "Building microservices containers..."
	docker build -t skylineiq-backend:latest -f apps/backend/Dockerfile .
	docker build -t skylineiq-websocket-gateway:latest -f apps/websocket-gateway/Dockerfile .
	docker build -t skylineiq-ai-service:latest -f apps/ai-service/Dockerfile .
	docker build -t skylineiq-notification-service:latest -f apps/notification-service/Dockerfile .
	docker build -t skylineiq-frontend:latest -f apps/frontend/Dockerfile .

test:
	@echo "Executing python backend tests..."
	powershell -Command "$$env:PYTHONPATH='apps;packages'; python -m pytest apps/backend/tests"

lint:
	@echo "Linting backend services..."
	python -m flake8 apps/backend/app --count --select=E9,F63,F7,F82 --show-source --statistics

db-up:
	@echo "Spinning up backends docker compose structures..."
	docker-compose up -d

db-down:
	@echo "Tearing down backends docker compose structures..."
	docker-compose down

run-backend:
	@echo "Launching FastAPI Backend Gateway on Port 8000..."
	powershell -Command "$$env:PYTHONPATH='apps;packages'; uvicorn apps.backend.app.main:app --reload --port 8000"

run-gateway:
	@echo "Launching WebSocket Gateway on Port 8001..."
	powershell -Command "$$env:PYTHONPATH='apps;packages'; uvicorn apps.websocket-gateway.main:app --reload --port 8001"

run-ai:
	@echo "Launching AI Inference Service on Port 8002..."
	powershell -Command "$$env:PYTHONPATH='apps;packages'; uvicorn apps.ai-service.main:app --reload --port 8002"

run-notifications:
	@echo "Launching Outbound Alerts Worker..."
	powershell -Command "$$env:PYTHONPATH='apps;packages'; python apps/notification-service/main.py"

run-frontend:
	@echo "Launching Next.js Frontend App on Port 3000..."
	cd apps/frontend && npm run dev
