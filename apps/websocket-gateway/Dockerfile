# --- Build Stage ---
FROM python:3.11-slim AS builder

WORKDIR /build

RUN pip install --no-cache-dir --user fastapi uvicorn redis pyyaml

# --- Production Stage ---
FROM python:3.11-slim AS runner

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /root/.local /root/.local
COPY apps/websocket-gateway ./apps/websocket-gateway
COPY packages ./packages

ENV PATH=/root/.local/bin:$PATH
ENV PYTHONPATH=/app

EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8001/health || exit 1

ENTRYPOINT ["uvicorn", "apps.websocket-gateway.main:app", "--host", "0.0.0.0", "--port", "8001"]
