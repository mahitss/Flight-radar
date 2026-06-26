# Security Architecture Policy

SkylineIQ implements MNC-level security standards across REST and WebSocket APIs.

## 1. Authentication & Token Management
- **JWT (Json Web Tokens)**:
  - Access Token: Expires in 15 minutes.
  - Refresh Token: Expires in 7 days.
- **OAuth2**: Placeholder hooks exist for Google and GitHub social logins.
- **RBAC (Role-Based Access Control)**:
  - Roles: `Guest` (readonly map), `User` (save alerts), `Premium` (24h flight track replay), `Enterprise` (unlocked raw logs), `Administrator` (manage models).
  - Rate Limiter: Per-IP token bucket limits API abuse.

## 2. Infrastructure Security
- **Secrets Management**: DB credentials and token signature keys are injected via K8s Secrets, never committed to git.
- **TLS/HTTPS**: Standard ingress enforces TLS 1.3 encryption.
- **CORS/CSP**: Cross-Origin Resource Sharing is locked to approved domains.
- **SQL Injection Prevention**: SQLAlchemy parameterized parameters prevent SQL Injection.
