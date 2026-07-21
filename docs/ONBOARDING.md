# Contributor onboarding

## Fast path

1. Install Python 3.11+, Node 18+, Docker and GNU Make.
2. Run `docker compose up -d` for local backing services.
3. Run `pip install -r apps/backend/requirements.txt`.
4. Run `PYTHONPATH=apps python -m pytest apps/backend/tests`.
5. Run `cd apps/frontend && npm ci && npm run dev`.

The default development environment may use demo seed data. Production and staging require `DATABASE_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS`, and `ENABLE_DEMO_DATA=false`.

## Before opening a pull request

```text
python -m compileall -q apps/backend/app apps/websocket-gateway
PYTHONPATH=apps python -m pytest apps/backend/tests
cd apps/frontend && npm run lint -- --quiet
cd apps/frontend && npx tsc --noEmit
cd apps/frontend && npm run build
```

Include the changed boundary, test evidence, operational impact, migration/rollback plan, and documentation updates in the pull request.
