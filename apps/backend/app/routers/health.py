import time
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Dict, Any

from packages.database.database import get_db, redis_client, es_client
from backend.app.core.config import settings

router = APIRouter(tags=["Observability"])

# In-memory metrics storage for local fallback when prometheus_client is absent
metrics_store = {
    "adsb_frames_processed_total": 0,
    "websocket_connections_active": 0,
    "ai_inference_duration_seconds": 0,
    "database_query_duration_seconds": 0
}

try:
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, REGISTRY
    PROMETHEUS_AVAILABLE = True
    
    # Initialize Prometheus instrumentation
    FRAMES_COUNTER = Counter("adsb_frames_processed_total", "Total ADS-B transponder frames processed")
    SOCKETS_GAUGE = Gauge("websocket_connections_active", "Number of active client WebSocket connections")
    AI_LATENCY = Histogram("ai_inference_duration_seconds", "AI microservice inference latency in seconds")
    DB_LATENCY = Histogram("database_query_duration_seconds", "SQL/TimescaleDB query execution latency")
except ImportError:
    PROMETHEUS_AVAILABLE = False

@router.get("/live")
def liveness_probe():
    """K8s Liveness probe returns status instantly to confirm runtime is active."""
    return {"status": "alive", "timestamp": time.time()}

@router.get("/ready")
def readiness_probe(db: Session = Depends(get_db)):
    """K8s Readiness probe verifies dependencies (PostgreSQL/Redis) are ready to handle requests."""
    # Check Database
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database dependency is not ready.")
        
    # Check Redis
    try:
        redis_client.ping()
    except Exception:
        raise HTTPException(status_code=503, detail="Cache dependency is not ready.")
        
    return {"status": "ready"}

@router.get("/health", response_model=Dict[str, Any])
def health_check(db: Session = Depends(get_db)):
    """Exposes deep health checks of TimescaleDB, Redis, and Elasticsearch."""
    db_status = "healthy"
    redis_status = "healthy"
    es_status = "healthy"
    
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unhealthy"
        
    try:
        redis_client.ping()
    except Exception:
        redis_status = "unhealthy"
        
    if es_client:
        try:
            if not es_client.ping():
                es_status = "unhealthy"
        except Exception:
            es_status = "unhealthy"
    else:
        es_status = "disabled/offline_fallback"

    status_code = 200
    if db_status == "unhealthy" or redis_status == "unhealthy":
        status_code = 503

    return {
        "status": "healthy" if status_code == 200 else "unhealthy",
        "service": "skylineiq-api",
        "version": settings.API_VERSION,
        "environment": settings.ENVIRONMENT,
        "data_source": "demo" if settings.ENABLE_DEMO_DATA else "provider",
        "dependencies": {
            "timescaledb": db_status,
            "redis": redis_status,
            "elasticsearch": es_status
        }
    }

@router.get("/metrics")
def get_metrics():
    """Exposes Prometheus-formatted metrics logs for scraping."""
    if PROMETHEUS_AVAILABLE:
        SOCKETS_GAUGE.set(len(redis_client.hgetall("active_positions")) if hasattr(redis_client, "hgetall") else 3)
        return Response(content=generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)
    
    # Custom fallback representation matching Prometheus format
    prometheus_data = f"""# HELP adsb_frames_processed_total Total ADS-B transponder frames processed
# TYPE adsb_frames_processed_total counter
adsb_frames_processed_total {metrics_store['adsb_frames_processed_total']}

# HELP websocket_connections_active Number of active client WebSocket connections
# TYPE websocket_connections_active gauge
websocket_connections_active {metrics_store['websocket_connections_active']}

# HELP ai_inference_duration_seconds Average AI microservice inference latency
# TYPE ai_inference_duration_seconds gauge
ai_inference_duration_seconds {metrics_store['ai_inference_duration_seconds']}

# HELP database_query_duration_seconds SQL/TimescaleDB query execution latency
# TYPE database_query_duration_seconds gauge
database_query_duration_seconds {metrics_store['database_query_duration_seconds']}
"""
    return Response(content=prometheus_data, media_type="text/plain; version=0.0.4")
