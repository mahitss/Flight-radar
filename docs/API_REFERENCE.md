# API Reference: SkylineIQ REST & WebSocket Services

All APIs are versioned under `/api/v1/` and `/api/v2/`.

## 1. REST Gateway Endpoints

### Authentication
- `POST /api/v1/auth/register`: Create user profile.
- `POST /api/v1/auth/login`: Authenticate and retrieve Access and Refresh JWT tokens.
- `GET /api/v1/auth/me`: Retrieve current authenticated profile (Bearer authentication token required).

### Flights & Telemetry
- `GET /api/v1/flights/active`: Retrieve a list of all active airborne plane markers.
- `GET /api/v1/flights/{id}/trail`: Retrieve historical route coordinates for the map path trail.
- `POST /api/v1/flights/ingest`: Push Mode S transponder Hex frame bundles.

### Weather Services
- `GET /api/v1/weather/metar/{icao}`: Retrieve parsed METAR meteorological reports.
- `GET /api/v1/weather/overlays`: Get active rain precipitation grids coordinates.

### Observability
- `/health`: Comprehensive deep dependency connection checks.
- `/live`: Kubernetes liveness probe.
- `/ready`: Kubernetes readiness probe.
- `/metrics`: Prometheus metrics scraping target.

## 2. WebSocket gateway
- `WS /ws/positions`: Live real-time aircraft updates streaming endpoint.
  - Subscribes to Redis Pub/Sub positions updates.
  - Handles presence, heartbeats (pings/pongs), and recovery (dumps cached active plane list upon connection).
