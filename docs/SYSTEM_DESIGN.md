# System Design Document: SkylineIQ Enterprise Platform

SkylineIQ is an enterprise aviation intelligence platform processing high-throughput transponder telemetry. This document outlines the physical and logical architecture.

## 1. High-Level Ingestion Flow
1. **ADS-B Receivers**: Ground stations track Mode S transponder broadcast frames and forward bundles.
2. **REST/Stream API Gateway**: Receivers stream hex payloads to `/api/v1/flights/ingest` or directly to a Redpanda (Kafka) topic (`flight.raw`).
3. **Event Stream Decoders**: Stream processors consume raw packets and decode aircraft ID, velocity, and altitude coordinates.
4. **Enrichment & Database Hydration**: Decoded positions are evaluated for GPS anomalies, delayed schedules are predicted, and details are written to TimescaleDB.
5. **Real-time Distribution**: Processed updates are published to Redis (`flight_positions` channel) for WebSocket consumption.

## 2. Analytical Services Topology
- **AI Inference Engine (`ai-service`)**: Exposes microservices endpoints executing delay predictions and tracking anomaly analytics.
- **Outbound Alerts Distributor (`notification-service`)**: Handles email safety logs, Slack blocks, and Discord embeds.
- **Zustand Client UI**: Next.js client featuring virtualized scrolling rows and METAR weather maps.

## 3. High Availability & Scalability
- **Auto-Scaling Node Groups**: Deployments scale using Kubernetes Horizontal Pod Autoscaler (HPA) targeting CPU utilization.
- **Failovers**: Services use cache-fallback strategies to continue execution during backing service dropouts.
