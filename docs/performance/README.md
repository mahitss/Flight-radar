# Performance evidence

Performance claims belong here only when produced by a repeatable benchmark. Each report should record commit SHA, environment, dataset size, concurrency, duration, p50/p95/p99 latency, error rate, CPU, memory and throughput.

Recommended commands:

- API: `k6 run benchmarks/api.js`
- WebSocket: `k6 run benchmarks/websocket.js`
- Frontend: Lighthouse CI against the production build
- Database: the documented query plan and fixture size

Do not publish a capacity number without the corresponding raw output and chart.
