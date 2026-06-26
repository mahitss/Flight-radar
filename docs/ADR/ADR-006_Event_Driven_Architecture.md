# ADR-006: Event-Driven Topology for Telemetry Streams

## Status
Accepted

## Context
Aviation platform telemetry requires high processing speeds. Coupling the ingestion simulator directly to database writes, anomaly checking, delay scoring, and WebSocket distribution causes blocking calls and limits throughput.

## Problem
We need to decouple ingestion nodes (receivers) from heavy analytical workloads (AI delay predictions, physical spoofing checks, and email alerts) to prevent frame loss during peak hours.

## Alternatives
1. **Synchronous REST Monolith**: Low complexity, but blocking database transactions lead to server timeouts.
2. **Asynchronous Thread Pools**: Solves local blocking but cannot scale horizontally across server nodes.
3. **Event-Driven Architecture (EDA)**: Decentralized processing based on publish-subscribe events.

## Decision
We select **Event-Driven Architecture (EDA)**. Ingestion nodes publish raw frames to Redpanda logs. Independent stream processors consume, enrich, score, and write. Processors publish clean coordinates to Redis Pub/Sub, and anomalies are forwarded to the notification service.

## Consequences
- **Loose Coupling**: Analytical services can be modified or restarted without affecting the ingestion loop.
- **Horizontal Scaling**: Stream processor workers can scale dynamically under heavy air traffic loads.
- **Resilience**: If a database or AI service goes down, event streams queue up in Redpanda, preventing data loss.
