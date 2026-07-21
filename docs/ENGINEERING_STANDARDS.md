# Engineering standards

- Prefer small modules with one responsibility and explicit dependencies.
- Keep domain logic independent of Redis, HTTP, SQLAlchemy and provider SDKs.
- Every endpoint gets a bounded input model, response model, error behavior and test.
- Never log credentials, tokens, full connection strings or personal data.
- Use timezone-aware UTC timestamps for new code.
- Prefer measured data and explicit empty states over plausible fallback numbers.
- Every long-running task needs cancellation, timeout and retry behavior.
- UI data fetching must expose loading, error, empty and success states.
- New dependencies require a documented reason and vulnerability review.
