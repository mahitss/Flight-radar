# Architecture Design Document: SkylineIQ Monorepo

This document details the architectural boundaries and patterns applied inside the SkylineIQ Monorepo codebase.

## 1. Monorepo Organization
SkylineIQ isolates deployment runtimes from common code assets by employing a decoupled monorepo layout:

*   **`apps/`**: Holds independent microservice applications (core backend API, WebSocket gateways, notification workers, ML engines, and Next.js frontend).
*   **`packages/`**: Shareable code libraries (multi-environment configuration files, JSON structured logging handlers, database wrappers, schemas).
*   **`infrastructure/`**: Declarations for cloud infrastructures (Terraform configurations, Helm values, Kubernetes charts).
*   **`monitoring/`**: Scraping rules for Prometheus and Grafana dashboards.

## 2. Shared Library Boundaries
No service should access another service's internal directories directly. All shared definitions are imported from the unified `packages/` workspace:

*   `import packages.config`: Configuration loaders.
*   `import packages.logger`: JSON correlation loggers.
*   `import packages.database`: TimescaleDB / Redis client connections.

## 3. Communication Patterns
- **Synchronous REST Calls**: Used for system query actions (e.g. flight search, user login, METAR reports).
- **Asynchronous Event-Driven Stream Processing**: Used for real-time telemetry ingestion. Hex transponder frames queue up in Redpanda (Kafka) logs and are processed asynchronously.
- **Publish-Subscribe Broadcasters**: Used for real-time WebSocket coordinate streaming (via Redis Pub/Sub channels).
