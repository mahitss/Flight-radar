# SkylineIQ architecture review

## Scope and evidence

Reviewed the tracked Python services, Next.js app routes/components, shared packages, tests, Compose, Kubernetes, Helm values, Terraform and CI configuration. The repository currently has a coherent vertical slice, but it is not a fully separated v1.0 platform.

## Findings

| Finding | Evidence | Impact | Decision |
| --- | --- | --- | --- |
| API composition is concentrated | `apps/backend/app/main.py` owns startup seeding, WebSocket broadcasting, Redis subscription and router composition | Hard to test and reason about; startup failures affect unrelated concerns | Keep router composition in `main.py`, extract seeders and connection lifecycle into application services |
| Persistence boundaries are duplicated | `apps/backend/app/core/db.py` and `packages/database/database.py` both expose database/Redis concerns | Different routes can use different sessions and transaction semantics | Standardize on one database package and make adapters explicit |
| Provider boundaries are implicit | Weather, Elasticsearch and Redis clients are constructed at import time | Tests and deployments inherit environment side effects | Introduce provider interfaces and dependency injection at application startup |
| UI pages are oversized | Dashboard, map and landing pages combine fetching, state, visualization and layout | High change risk and weak test seams | Split data hooks, view-models and presentation components incrementally |
| Typed contracts are incomplete | Several APIs return `dict`/`List[dict]`; frontend still has legacy `any` payloads | Contract drift and runtime-only failures | Promote Pydantic response models and generate a typed client |
| Infrastructure is incomplete as a chart | Helm contains values without chart templates | A values file cannot deploy a release | Add a real chart or mark Kubernetes manifests as the canonical deploy path |
| Event delivery has multiple owners | Backend and gateway both interact with Redis position events | Duplicate fan-out and difficult recovery semantics | Gateway owns external WebSocket delivery; backend publishes domain events only |

## Architecture decisions

1. Use a modular monolith boundary for the REST API first: routers → application services → repositories/providers. Do not add another broker or state library until measured need exists.
2. Keep Redis and provider clients behind ports so local tests can use deterministic fakes without changing domain code.
3. Treat telemetry as an append-only event stream and expose projections (active flight, airport analytics, replay) as read models.
4. Keep demo data behind an explicit development flag. A production environment must show an empty/unknown state when no provider is connected.
5. Require every new API endpoint to declare request/response models, bounded pagination, error behavior and a test.

## Refactoring order

P0: provider injection, unified database session, API error envelope, and event ownership.

P1: generated frontend client, repository/application service split, typed chart DTOs, and browser E2E seams.

P2: independent ingestion and projection workers, schema migrations, and measured stream scaling.
