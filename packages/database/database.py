import json
import time
import logging
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import redis

# Use packages path to load shared settings
from packages.config.config_loader import settings

logger = logging.getLogger(__name__)

# ==============================================================================
# 1. TimescaleDB / PostgreSQL Setup
# ==============================================================================
try:
    engine = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 3})
    connection = engine.connect()
    connection.close()
    logger.info("Database client successfully connected to TimescaleDB / PostgreSQL.")
except Exception as e:
    logger.warning(
        f"Failed to connect to TimescaleDB at {settings.DATABASE_URL} ({e}). "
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


# ==============================================================================
# 2. Redis Caching & Pub/Sub Setup
# ==============================================================================
class InMemoryRedisMock:
    """A thread-safe in-memory Redis mock for fallback execution when Redis in Docker is off."""
    def __init__(self):
        self.store = {}
        self.listeners = []
        logger.info("Initialized In-Memory Redis Mock.")

    def ping(self):
        return True

    def set(self, key, value, ex=None):
        self.store[key] = value
        return True

    def get(self, key):
        return self.store.get(key)

    def delete(self, key):
        if key in self.store:
            del self.store[key]
            return True
        return False

    def hset(self, name, key=None, value=None, mapping=None):
        if name not in self.store:
            self.store[name] = {}
        if mapping:
            self.store[name].update(mapping)
        else:
            self.store[name][key] = value
        return True

    def hgetall(self, name):
        val = self.store.get(name, {})
        return {k: str(v) for k, v in val.items()}

    def hdel(self, name, *keys):
        if name in self.store:
            for k in keys:
                if k in self.store[name]:
                    del self.store[name][k]
            return True
        return False

    def publish(self, channel, message):
        for listener in self.listeners:
            if listener.get("channel") == channel:
                listener["callback"](message)
        return len(self.listeners)

    def pubsub(self):
        return InMemoryPubSub(self)

class InMemoryPubSub:
    def __init__(self, mock_redis):
        self.mock_redis = mock_redis
        self.listeners = []

    def subscribe(self, **kwargs):
        for channel, callback in kwargs.items():
            self.mock_redis.listeners.append({
                "channel": channel,
                "callback": callback
            })

    def get_message(self, ignore_subscribe_messages=False, timeout=0):
        return None

try:
    redis_client = redis.Redis(
        host=settings.REDIS_HOST, 
        port=settings.REDIS_PORT, 
        decode_responses=True,
        socket_timeout=2.0
    )
    redis_client.ping()
    logger.info("Database client successfully connected to Redis server.")
except Exception as e:
    logger.warning(f"Failed to connect to Redis at {settings.REDIS_HOST}:{settings.REDIS_PORT} ({e}). Falling back to In-Memory cache.")
    redis_client = InMemoryRedisMock()


# ==============================================================================
# 3. Elasticsearch client helper indicators
# ==============================================================================
ES_AVAILABLE = False
try:
    from elasticsearch import Elasticsearch
    es_client = Elasticsearch(settings.ELASTICSEARCH_URL, request_timeout=2.0)
    # Ping to check status
    if es_client.ping():
        ES_AVAILABLE = True
        logger.info("Database client successfully connected to Elasticsearch.")
    else:
        es_client = None
        logger.warning("Elasticsearch is running but failed ping validation. Falling back to DB search indexes.")
except Exception as ex:
    logger.warning(f"Elasticsearch not reachable at {settings.ELASTICSEARCH_URL} ({ex}). Falling back to DB search indexes.")
    es_client = None
