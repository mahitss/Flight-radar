# SkylineIQ security assessment

## Positive controls verified

- JWT signing is environment-configured; production/staging refuse an absent secret.
- CORS origins are environment-configured rather than wildcard credentialed access.
- Kubernetes database/JWT values are sourced from a Secret reference.
- Production refuses silent SQLite fallback.
- Rate limiting exists at the API dependency boundary.
- Security headers and request IDs are emitted by the REST service.
- Refresh tokens are session-bound and rotated.

## Findings

| Risk | Severity | Evidence | Required action |
| --- | --- | --- | --- |
| Provider and cloud secrets depend on external provisioning | High | `skylineiq-secrets` is referenced but not provisioned in-repo | Use AWS Secrets Manager + External Secrets and verify rotation in staging |
| API error details are not yet one uniform envelope | Medium | Routers return mixed `detail` strings and dictionaries | Add shared exception handlers and publish an error schema |
| Browser E2E security coverage is absent | Medium | Backend tests exist; no browser/auth CSRF/XSS suite | Add Playwright tests for login, refresh, logout and protected routes |
| Dependency/container scanning is not a release gate | Medium | CI builds and tests but does not scan SBOM/images | Add `npm audit`, pip-audit, Trivy and secret scanning to CI |
| Operational auth policy is incomplete | Medium | Registration creates unverified accounts; MFA/SSO is not implemented | Define enterprise identity requirements before v1.0 billing/teams |

No external penetration test or cloud configuration review was performed in this workspace. Those are release prerequisites, not assumptions.
