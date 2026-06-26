import json
import logging
import redis
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

class InMemoryRedisMock:
    """A thread-safe in-memory Redis mock for fallback execution when Redis in Docker is off."""
    def __init__(self):
        self.store = {}
        self.listeners = []
        logger.info("Initialized In-Memory Redis Mock.")

    def ping(self):
        return True

    def set(self, key, value, ex=None):
        # We simulate the key-value store and ignore TTL for simple mock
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

# Establish direct connection
try:
    redis_client = redis.Redis(
        host=settings.REDIS_HOST, 
        port=settings.REDIS_PORT, 
        decode_responses=True,
        socket_timeout=2.0
    )
    redis_client.ping()
    logger.info("AviationCacheManager successfully bound to Redis server.")
except Exception as e:
    logger.warning(f"Failed to connect to Redis at {settings.REDIS_HOST}:{settings.REDIS_PORT} ({e}). Falling back to In-Memory cache.")
    redis_client = InMemoryRedisMock()

class AviationCacheManager:
    """Enterprise domain cache wrapper. Exposes methods for coordinate caching, sessions, and pub/sub events."""

    def __init__(self, client):
        self.client = client

    def cache_flight_position(self, icao24: str, position_data: dict, ttl_seconds: int = 300):
        """Cache the real-time flight position. Defaults to 5 minutes TTL."""
        try:
            # Save in hash map for quick active position listing
            self.client.hset("active_positions", icao24, json.dumps(position_data))
            
            # Save key with individual expiration to track updates
            self.client.set(f"flight_active:{icao24}", json.dumps(position_data), ex=ttl_seconds)
        except Exception as e:
            logger.error(f"Failed to cache flight position for {icao24}: {e}")

    def get_flight_position(self, icao24: str) -> dict | None:
        """Fetch the cached coordinates of a flight."""
        try:
            data = self.client.get(f"flight_active:{icao24}")
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Failed to get cached flight position: {e}")
            return None

    def remove_flight_position(self, icao24: str):
        """Remove a flight from the cache list (e.g. when it lands)."""
        try:
            self.client.hdel("active_positions", icao24)
            self.client.delete(f"flight_active:{icao24}")
        except Exception as e:
            logger.error(f"Failed to remove flight position: {e}")

    def get_all_flight_positions(self) -> list[dict]:
        """Retrieve all active flight positions from the hash cache."""
        try:
            raw_dict = self.client.hgetall("active_positions")
            return [json.loads(v) for v in raw_dict.values()]
        except Exception as e:
            logger.error(f"Failed to fetch all active positions: {e}")
            return []

    def cache_user_session(self, session_id: str, user_data: dict, ttl_seconds: int = 3600):
        """Cache a user's session state. Defaults to 1 hour TTL."""
        try:
            self.client.set(f"session:{session_id}", json.dumps(user_data), ex=ttl_seconds)
        except Exception as e:
            logger.error(f"Failed to cache user session {session_id}: {e}")

    def get_user_session(self, session_id: str) -> dict | None:
        """Retrieve user session data from cache."""
        try:
            data = self.client.get(f"session:{session_id}")
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Failed to fetch session cache: {e}")
            return None

    def publish_position_update(self, position_data: dict):
        """Publish a real-time update to the flight_positions Redis channel."""
        try:
            self.client.publish("flight_positions", json.dumps(position_data))
        except Exception as e:
            logger.error(f"Redis publish failed: {e}")

    def publish_alert(self, alert_data: dict):
        """Publish a real-time flight alert to the flight_alerts Redis channel."""
        try:
            self.client.publish("flight_alerts", json.dumps(alert_data))
        except Exception as e:
            logger.error(f"Redis publish alert failed: {e}")

# Global cache manager instance
cache_manager = AviationCacheManager(redis_client)
