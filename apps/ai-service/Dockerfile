# --- Build Stage ---
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install FastAPI and microservice dependencies
RUN pip install --no-cache-dir --user fastapi uvicorn pydantic requests pyyaml

# --- Production Stage ---
FROM python:3.11-slim AS runner

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /root/.local /root/.local
COPY apps/ai-service ./apps/ai-service
COPY packages ./packages
COPY ml ./ml

ENV PATH=/root/.local/bin:$PATH
ENV PYTHONPATH=/app

EXPOSE 8002

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8002/health || exit 1

ENTRYPOINT ["uvicorn", "apps.ai-service.main:app", "--host", "0.0.0.0", "--port", "8002"]
