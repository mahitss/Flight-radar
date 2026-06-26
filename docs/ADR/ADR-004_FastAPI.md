# ADR-004: Choosing FastAPI for Gateway REST Router Services

## Status
Accepted

## Context
SkylineIQ requires high-throughput REST APIs to query active flights, airport schedules, and airline metrics. The gateway must validate input payloads, verify JWT access keys, and handle concurrent incoming connections.

## Problem
Django is heavy and includes unnecessary admin features. Flask is lightweight but lacks native async features and automated Pydantic schema validation.

## Alternatives
1. **Django**: Full-featured, but heavy runtime and blocking ORM limits async scaling.
2. **Flask**: Simple, but requires external plugins for schema validation and async loops.
3. **FastAPI**: Modern, async-first Python web framework based on ASGI.

## Decision
We select **FastAPI**. It has high performance (benchmarks comparable to Node and Go) and natively integrates Pydantic for validation and OpenAPI/Swagger documentation generation.

## Consequences
- Fast response times under 15ms for REST endpoints.
- Auto-generated Swagger documentation at `/docs` speeds up frontend team integrations.
- Native async support allows non-blocking database queries and HTTP fallbacks.
