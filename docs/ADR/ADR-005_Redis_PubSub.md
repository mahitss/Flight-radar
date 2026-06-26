# ADR-005: Choosing Redis Pub/Sub for WebSocket Broadcast

## Status
Accepted

## Context
SkylineIQ broadcasts real-time plane positions every 1-3 seconds to thousands of concurrent browser clients. Exposing the core FastAPI backend directly to these WebSocket connections creates memory pressure and limits scalability.

## Problem
We need to decouple the long-lived WebSocket connections from the core REST API engine and broadcast positions efficiently from the stream ingestion loop to active WebSocket gateways.

## Alternatives
1. **Direct Backend WebSockets**: Exposing WebSockets in the backend couples telemetry calculations with network distribution.
2. **Kafka/Redpanda Direct Subscriptions**: Subscribing thousands of browsers to Redpanda is complex and carries high consumer group overhead.
3. **Redis Pub/Sub**: High-performance, low-overhead broker.

## Decision
We select **Redis Pub/Sub** for telemetry message distribution. Processors publish clean coordinate logs to the `flight_positions` Redis channel, and independent WebSocket gateways subscribe and broadcast them.

## Consequences
- **Decoupled Gateway**: WebSocket gateway can scale independently without affecting the REST API.
- **Low latency**: Broadcast delay from Redis channel to clients is under 5ms.
- **Failover**: Local in-memory pub/sub structures provide offline development bypasses when Redis is not running.
