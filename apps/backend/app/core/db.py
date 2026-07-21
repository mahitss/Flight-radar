import logging
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

# Try to connect to primary TimescaleDB, fall back to SQLite if fails
try:
    engine = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 3})
    # Check connection
    connection = engine.connect()
    connection.close()
    logger.info("Successfully connected to TimescaleDB / PostgreSQL.")
except Exception as e:
    if settings.ENVIRONMENT.lower() in {"production", "staging"}:
        raise RuntimeError("Primary database is unavailable outside development; refusing SQLite fallback") from e
    safe_target = settings.DATABASE_URL.rsplit("@", 1)[-1]
    logger.warning(
        f"Failed to connect to TimescaleDB at {safe_target} ({e}). "
        f"Falling back to local SQLite at {settings.FALLBACK_DATABASE_URL}"
    )
    engine = create_engine(
        settings.FALLBACK_DATABASE_URL, 
        connect_args={"check_same_thread": False} if "sqlite" in settings.FALLBACK_DATABASE_URL else {}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
