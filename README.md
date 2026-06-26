# SkylineIQ – Enterprise Global Flight Tracking & Aviation Intelligence Platform

SkylineIQ is a production-grade, enterprise-scale global flight tracking and aviation intelligence platform designed to ingest raw Mode S transponder hex streams, globally decode coordinates using CPR (Compact Position Reporting), run real-time AI anomaly detection, forecast arrival delays, and distribute live updates via WebSockets and outbound alert channels.

## 🏛️ Monorepo Architecture

The workspace is organized as a high-performance monorepo:

*   **`apps/backend`**: FastAPI REST Gateway serving core flight database records, user RBAC, audits, and METAR weather reports.
*   **`apps/websocket-gateway`**: High-performance Node/Python WebSocket server distributing coordinates directly from Redis Pub/Sub channels to UI map canvases with presence tracking and ping-pong heartbeats.
*   **`apps/notification-service`**: Decoupled worker subscribing to Redis/Kafka streams, routing alerts to Slack webhooks, Discord embeds, and formal SMTP safety report emails.
*   **`apps/ai-service`**: Standalone ML inference server handling delay prediction regressors and telemetry spoofing checkers.
*   **`apps/ingestion`**: Simulator simulating Mode S DF17 transponder bundles (Ident, Pos, Vel).
*   **`apps/stream-processor`**: Raw stream parsing, CPR decoding, and db hydration processor.
*   **`ml/`**: Machine learning pipelines, dataset fittings, and registered model weight coefficients.
*   **`infrastructure/`**: IaC templates containing AWS Terraform HCL files, K8s deployments, and Helm variables.
*   **`monitoring/`**: Observability rule descriptors (Prometheus scraping config, Grafana panel JSONs).

## 🚀 Getting Started

### 1. Prerequisite Stores
Ensure Redis and PostgreSQL/TimescaleDB are running locally or via Docker:
```bash
docker-compose up -d
```

### 2. Standalone Services Startup
Run each microservice in separate terminal windows:
```bash
# Backend Core (Port 8000)
$env:PYTHONPATH="apps"; uvicorn apps.backend.app.main:app --reload

# WebSocket Gateway (Port 8001)
$env:PYTHONPATH="apps"; uvicorn apps.websocket-gateway.main:app --port 8001 --reload

# AI Inference Service (Port 8002)
$env:PYTHONPATH="apps"; uvicorn apps.ai-service.main:app --port 8002 --reload

# Notification Distributor
$env:PYTHONPATH="apps"; python apps/notification-service/main.py

# Ingestion Hex Simulator
python apps/ingestion/simulator.py
```

### 3. Frontend Map Dashboard
Navigate to the Next.js app and launch the server:
```bash
cd apps/frontend
npm run dev
```
Open `http://localhost:3000` to view the dark-mode flight radar canvas, virtualized listings, and METAR overlays.

## 🧪 Verification & Testing
Execute the complete integration test suite:
```bash
$env:PYTHONPATH="apps"; python -m pytest apps/backend/tests
```
