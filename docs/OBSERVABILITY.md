# Observability: Prometheus, Grafana, & OpenTelemetry

SkylineIQ uses a structured, standardized approach to monitor the health, throughput, latencies, and errors across the entire flight telemetry processing pipeline.

---

## 1. Port Assignments & Scraping Config

All microservices expose standard Prometheus endpoints on `/metrics` and status probes on `/health`, `/live`, and `/ready`.

| Microservice | Metrics Port | Path | Metrics Collected |
| :--- | :--- | :--- | :--- |
| `apps/backend` | `8000` | `/metrics` | HTTP Latency, active database pool status, API error rates |
| `apps/websocket-gateway` | `8001` | `/metrics` | Active WS connections count, WebSocket message write rate |
| `apps/ai-service` | `8002` | `/metrics` | ML inference scoring time, model accuracy confidence |
| `apps/stream-processor` | `8003` | `/metrics` | Ingest throughput, CPR decoding error rate, Redis cache hits |

---

## 2. Collected Observability Metrics

### A. System Infrastructure Metrics
- `process_cpu_seconds_total`: CPU usage of the microservice.
- `process_resident_memory_bytes`: Memory consumption.

### B. Business Telemetry Metrics
- `active_websocket_connections`: Current gauge of live connected web browsers.
- `cpr_decoding_errors_total`: Counter tracking corrupted position reports.
- `telemetry_ingest_rate_seconds`: Telemetry packets parsed per second.
- `ml_anomaly_inference_latency_seconds`: Histogram tracking PyTorch/Scikit anomaly score latency.

---

## 3. Distributed Tracing with OpenTelemetry

OpenTelemetry middleware extracts tracing headers (`X-Trace-ID`, `X-Request-ID`) from incoming client requests and pushes them across Redpanda and RPC scopes to allow full correlation.

```text
Request /api/v1/flights
 ├── Span 1: Backend Route Handling (HTTP 200)
 ├── Span 2: Redis cache query (1.2ms)
 └── Span 3: TimescaleDB SQL Read (4.5ms)
```

Structured JSON logs automatically output `trace_id` and `request_id` context fields, matching trace spans inside Jaeger or Grafana Tempo.
