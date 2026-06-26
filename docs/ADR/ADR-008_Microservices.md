# ADR-008: Why Microservices

## Status
Accepted

## Context
SkylineIQ processes multiple diverse workloads, including high-throughput ADS-B message ingestion, stateful stream processing, machine learning scoring, notification triggers, static data CRUD endpoints, and browser rendering.

## Problem
In a single monolith architecture, these workloads compete for resources. For example, a spike in raw telemetry traffic could cause the stream processor to starve the REST API thread pool, making the dashboard unresponsive. Similarly, a high-CPU anomaly detection ML process could exhaust resources and bring down the entire platform.

## Alternatives
1. **Monolithic Architecture**: A single large service. (Easiest to deploy initially, but poor scalability, lacks fault isolation, and leads to technology lock-in).
2. **Modular Monolith**: Separated packages inside a single deployment. (Better code organization, but still shares runtime resources and memory spaces).
3. **Microservices Architecture**: Independently deployable services communicating via network protocols and event streaming.

## Decision
We adopt a **Microservices Architecture** to partition responsibilities:
- `apps/ingestion`: Handles sensor data feeds.
- `apps/stream-processor`: Performs parsing and CPR decoding.
- `apps/websocket-gateway`: Manages frontend connections.
- `apps/ai-service`: Serves ML forecasting models.
- `apps/notification-service`: Triggers external alerts.
- `apps/backend`: Serves REST traffic.
- `apps/frontend`: Serves UI layouts.

## Consequences
- **Independent Scaling**: Telemetry ingestion can scale up during peak flight traffic hours without scaling the AI service or frontend.
- **Technology Alignment**: The frontend uses Next.js, the ML component uses scikit-learn/PyTorch, and high-performance ingestion runs in lightweight Python/C routines.
- **Failure Domain Isolation**: A failure in the notification service or AI service will not prevent live tracking data from streaming to the map.
- **Increased Operations Complexity**: Requires service discovery, distributed tracing, shared packages (`packages/`), and container orchestration (Docker Compose/Kubernetes).
