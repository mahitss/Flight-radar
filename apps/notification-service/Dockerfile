# --- Build Stage ---
FROM python:3.11-slim AS builder

WORKDIR /build

RUN pip install --no-cache-dir --user redis pyyaml confluent-kafka || true

# --- Production Stage ---
FROM python:3.11-slim AS runner

WORKDIR /app

COPY --from=builder /root/.local /root/.local
COPY apps/notification-service ./apps/notification-service
COPY packages ./packages

ENV PATH=/root/.local/bin:$PATH
ENV PYTHONPATH=/app

ENTRYPOINT ["python", "apps/notification-service/main.py"]
