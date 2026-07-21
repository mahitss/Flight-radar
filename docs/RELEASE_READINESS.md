# SkylineIQ release readiness

## Current recommendation

Ship a signed `0.1.x` staging release. Do not label this repository `v1.0.0` until real provider, cloud, load and browser evidence is attached.

## Gates

- [x] Backend test suite passes (14 tests in the last full run).
- [x] Frontend typecheck and production build pass.
- [x] Frontend lint error gate passes.
- [x] Secret values are externalized from deployment source.
- [x] Liveness/readiness/health endpoints exist.
- [ ] Provider contract tests run against a licensed live feed.
- [ ] `pip-audit`, `npm audit`, secret scan and container scan are green.
- [ ] Playwright smoke suite covers authentication, map, search, replay and alerts.
- [ ] k6/Locust results are stored under `docs/performance/`.
- [ ] Rollback and database migration drills pass in staging.
- [ ] Prometheus/Grafana/Loki/Jaeger alerts are verified against fault injection.

## Rollback plan

Deploy immutable image tags, keep the previous manifest/image available, run backward-compatible migrations first, and revert application images before reverting schema changes. Never use `latest` as the only rollback reference.
