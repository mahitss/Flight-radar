# Changelog

All notable changes to the SkylineIQ platform will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [2.1.0] - 2026-06-26
### Added
- **Dark Mode Landing Page**: Implemented custom pixel-perfect landing page at `/` with high-performance Framer Motion transitions and Mux streaming background player via `hls.js`.
- **3D Aircraft Visualizer**: Dynamic perspective aircraft SVGs with blinking warning strobes and contrails sliding over active routes.
- **WebSocket Gateway ADRs**: Formalized decisions for socket scaling and decoupling (ADR-007 and ADR-008).
- **Incident Response Handbooks**: Added structured Runbooks, observability ports index, DR policies, and backup schedules.

### Fixed
- Fixed string upper check typo in [useFlightStore.ts](file:///c:/Users/pc/OneDrive/Desktop/Plane%20radar%20live/apps/frontend/src/store/useFlightStore.ts#L130).
- Fixed CSS optimizer error in [globals.css](file:///c:/Users/pc/OneDrive/Desktop/Plane%20radar%20live/apps/frontend/src/app/globals.css#L1) by shifting font import to the top line.

---

## [2.0.0] - 2026-06-25
### Added
- **Shared Monorepo Packages**: Re-engineered core logic into reusable workspaces (`packages/config`, `packages/logger`, `packages/database`, `packages/shared`).
- **Structured JSON Logging**: Standardized logs outputted as JSON lines carrying trace, request, and ICAO parameters.
- **Dockerization**: Wrote multi-stage deployment Dockerfiles and Makefiles for all apps.
- **System Observability**: Implemented health metrics scraping target, including `/health`, `/live`, `/ready`, and `/metrics` routes.
- **Architecture Documentation**: Wrote 6 ADRs (ADR-001 through ADR-006) and initial operations handbooks.
