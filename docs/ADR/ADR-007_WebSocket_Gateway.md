# ADR-007: Why WebSocket Gateway

## Status
Accepted

## Context
A real-time flight tracking interface needs to push live coordinate, heading, and speed updates to hundreds of thousands of concurrent client browsers. Standard HTTP polling introduces heavy web server overhead, latency, and database query load. WebSockets provide the necessary full-duplex persistent connection channels.

## Problem
Handling persistent WebSocket connections inside the core FastAPI REST gateway can degrade performance. Maintaining thousands of open TCP sockets consumes memory and blocks the event loop with socket I/O, which increases response latencies for standard REST requests (like airline stats, user profiles, or airport queries).

## Alternatives
1. **Integrated WebSockets**: Run WebSockets on the same FastAPI process group. (High resource contention, API latency degradation).
2. **Server-Sent Events (SSE)**: Unidirectional streaming. Useful, but lacks bidirectionality and is prone to browser connection limits under older HTTP/1.1 protocols.
3. **Dedicated WebSocket Gateway**: Decouple WebSocket socket-handling into a separate process group (`apps/websocket-gateway`) bridged via a message broker (Redis Pub/Sub).

## Decision
We choose to implement a standalone **WebSocket Gateway** microservice. The gateway's sole responsibility is maintaining client socket connections, subscribing to Redis Pub/Sub channels, and forwarding incoming stream updates to users.

## Consequences
- **Workload Isolation**: REST API servers remain stateless and free of socket management overhead.
- **Horizontal Scalability**: The WebSocket gateway can scale independently behind a load balancer (e.g., using Kubernetes replica sets).
- **Fault Tolerance**: If the websocket service crashes due to a client-side connection storm, the rest of the application (REST API, Ingestion, AI scoring) continues running unaffected.
