# SkylineIQ platform gap analysis

Generated from the repository audit on 21 July 2026. This is an evidence-backed engineering review, not a claim that external providers or production infrastructure are already connected.

## Executive summary

SkylineIQ has a strong vertical slice: a Next.js product surface, FastAPI services, a relational aviation model, Redis-backed position events, a WebSocket gateway, deployment manifests, and an existing test suite. It was not yet safe to call production-complete because several boundaries were implicit or unsafe: demo data was seeded unconditionally, the API accepted wildcard credentialed CORS, secrets existed in infrastructure source, the frontend hardcoded localhost endpoints, CI allowed lint failures, and the WebSocket endpoint performed competing reads.

## Findings and disposition

| Area | Evidence | Risk | Disposition |
| --- | --- | --- | --- |
| Data authenticity | Backend startup seeded demo flights on every environment; UI used fallback example values | Operators could mistake demo telemetry for provider data | Demo seeding is now controlled by `ENABLE_DEMO_DATA`; health reports the source |
| Synthetic analytics | Airport hourly and airline analytics had random/reputation fallback values | Executive metrics could look plausible while being unmeasured | Removed random/fallback operational values; APIs now return measured series or empty data |
| Authentication | JWT secret was a source constant | Token forgery and cross-environment sessions | Configured `JWT_SECRET_KEY` is required outside development; development uses an ephemeral key |
| Network security | API and gateway allowed `*` origins with credentials | Cross-origin credential exposure | Origins are configured from environment |
| Secrets | RDS password appeared in Terraform and Kubernetes ConfigMap | Credential disclosure and rotation failure | RDS-managed secret + Kubernetes `Secret` references |
| Database reliability | Any primary DB failure silently selected SQLite | Split-brain or data loss in production | SQLite fallback is development-only |
| Frontend deployment | Multiple screens called `http://localhost:8000` | Production UI points at a developer laptop | Shared `NEXT_PUBLIC_API_URL` configuration |
| CI quality gate | Frontend lint was ignored and Python setup used an invalid key | Broken code could merge | Corrected setup, `npm ci`, lint and build gates |
| Runtime observability | Health endpoints existed but lacked source/version context | Slow diagnosis and ambiguous readiness | Health contract now includes service metadata and dependency state |
| WebSocket lifecycle | Gateway endpoint and receiver task both read from the same socket | Runtime race and dropped connections | Receiver ownership is being made single-owner in the gateway |

## Remaining blockers before a public production launch

1. Configure and license a real ADS-B provider (OpenSky, AviationStack, AirLabs, or an approved receiver) and add provider contract tests.
2. Provision the externally referenced `skylineiq-secrets` Kubernetes Secret through AWS Secrets Manager / External Secrets; never commit its values.
3. Run load and soak tests against the deployed API, Redis, stream processor and gateway. Store measured reports under `docs/performance/`.
4. Replace remaining legacy UI `any` payloads and warnings with generated API types.
5. Add browser E2E coverage for authentication, map updates, replay, search and notification acknowledgement.
6. Deploy Prometheus, Grafana, Loki and Jaeger and verify alert rules against real traffic.

## Release gate

The repository is ready for a staging deployment when backend tests, frontend typecheck/build/lint, secret injection, provider contract tests, and a smoke test of `/live`, `/ready`, `/health`, `/metrics`, REST and WebSocket paths pass in the same environment.
