# ADR-001: Choosing Redpanda over Apache Kafka

## Status
Accepted

## Context
Flight telemetry coordinates and ADS-B hex frame streams require an event log with sub-millisecond tail latencies. In addition, the developer experience needs to remain lightweight. Apache Kafka is the standard event log but requires a heavy JVM footprint and ZooKeeper (or complex KRaft configurations).

## Problem
Running Apache Kafka locally during development consumes 1.5GB+ of RAM and requires manual container configurations. This slows down developer productivity and limits local test execution on standard laptops.

## Alternatives
1. **Apache Kafka (JVM)**: Heavy resource utilization, slow startup times.
2. **RabbitMQ**: Excellent for routing, but lacks high-throughput historical replay logs.
3. **Redpanda**: A modern C++ based event log compatible with the Kafka API.

## Decision
We choose **Redpanda** as the primary event log. Redpanda implements the Kafka API protocol in C++ with a thread-per-core architecture, requiring zero JVM overhead.

## Consequences
- **RAM footprint** drops from 1.5GB to under 250MB.
- **Startup time** drops from 45 seconds to under 2 seconds.
- Kafka producer and consumer scripts (using standard client libraries like `confluent-kafka`) require zero modification and remain 100% compatible.
