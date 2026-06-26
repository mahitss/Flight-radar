# SkylineIQ Platform Engineering Roadmap

This document outlines the short-term, medium-term, and long-term goals for the SkylineIQ global flight tracking platform.

---

## 📅 Milestone Timeline

### Phase 1: Ingestion & Telemetry Backbone (Current - Released)
- [x] Monorepo monostructure with isolated services.
- [x] High-throughput CPR decoding stream processor.
- [x] Unified packages interface for DB, logging, and configurations.
- [x] Transparent dark mode landing page and animated 3D flight paths.

### Phase 2: High Scale & Clustering (Next 6 Months)
- [ ] Transition local SQLite database layer to a distributed cluster:
  - PostgreSQL with **TimescaleDB** extensions for scalable metric partitions.
  - **Redpanda** production clustering configuration with 3 active broker partitions.
- [ ] Integrate **Jaeger** distributed tracing instrumentation inside core python routes.
- [ ] Build Grafana Dashboard templates for consumer lag and system metrics tracking.
- [ ] Add Redis clustering configs under `infrastructure/terraform`.

### Phase 3: Advanced ML Forecasting (Next 12 Months)
- [ ] Deploy custom transformer-based arrival prediction neural nets in `apps/ai-service`.
- [ ] Expand the LLM Copilot interface to support multi-turn conversation and vector searches on global airport ground charts.
- [ ] Add offline training scripts using Ray or PyTorch Distributed.
- [ ] Implement automated model retraining trigger pipelines triggered by performance drift checks.
