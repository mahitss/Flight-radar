# Architecture decision report

## ADR-009 — Provider-backed analytics only

**Decision:** analytics endpoints return values derived from persisted telemetry/schedules, or an empty series when a source field is unavailable. Random/reputation fallback values are prohibited.

**Why:** plausible fabricated metrics are more dangerous than an explicit empty state in an aviation operations product.

## ADR-010 — Environment-owned secrets

**Decision:** database credentials and JWT signing keys are injected by the runtime secret manager. Development may use local values; staging and production fail fast when required secrets are absent.

## ADR-011 — Single WebSocket reader

**Decision:** the gateway connection receiver owns socket reads. The endpoint waits on that task and only performs lifecycle cleanup. No competing `receive_*` calls are permitted.

## ADR-012 — Standard API error envelope

**Decision:** HTTP errors, validation failures and unexpected exceptions use `{ error: { code, message, request_id, details? } }`; internal exception details are logged but not exposed.

## ADR-013 — Explicit frontend runtime boundary

**Decision:** browser API calls use `NEXT_PUBLIC_API_URL` through `src/lib/api.ts`; components must not embed deployment hosts.

## ADR-014 — Graceful degradation is typed

**Decision:** provider outages return explicit `available: false`/empty data states and user-facing retry UI. Degradation must be observable and must never silently become synthetic data.
