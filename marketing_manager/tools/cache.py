"""Search result cache with Redis backend and in-memory fallback.

When REDIS_URL is configured, uses Redis with TTL expiration for cross-session,
cross-process caching (ideal for web service deployments). When Redis is
unavailable or not configured, falls back to a thread-safe in-memory dict
(works for single-process CLI runs).
"""

import hashlib
import json
import logging
import threading

from ..settings import CACHE_TTL_SECONDS, REDIS_URL

logger = logging.getLogger(__name__)


def _cache_key(query: str, max_results: int, mode: str) -> str:
    """Deterministic cache key for a search query."""
    raw = json.dumps({"q": query.strip().lower(), "n": max_results, "m": mode}, sort_keys=True)
    return f"mm:search:{hashlib.sha256(raw.encode()).hexdigest()}"


class _InMemoryCache:
    """Thread-safe in-memory dict cache (no TTL, lives for process lifetime)."""

    def __init__(self):
        self._data: dict[str, dict] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> dict | None:
        with self._lock:
            return self._data.get(key)

    def set(self, key: str, value: dict, ttl: int | None = None) -> None:
        with self._lock:
            self._data[key] = value

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    @property
    def backend(self) -> str:
        return "in-memory"


class _RedisCache:
    """Redis-backed cache with TTL expiration."""

    def __init__(self, redis_client):
        self._redis = redis_client

    def get(self, key: str) -> dict | None:
        try:
            raw = self._redis.get(key)
            if raw is None:
                return None
            return json.loads(raw)
        except Exception as e:
            logger.warning("Redis GET failed for %s: %s", key, e)
            return None

    def set(self, key: str, value: dict, ttl: int | None = None) -> None:
        try:
            ttl = ttl or CACHE_TTL_SECONDS
            self._redis.setex(key, ttl, json.dumps(value, ensure_ascii=False))
        except Exception as e:
            logger.warning("Redis SET failed for %s: %s", key, e)

    def clear(self) -> None:
        try:
            for key in self._redis.scan_iter("mm:search:*"):
                self._redis.delete(key)
        except Exception as e:
            logger.warning("Redis CLEAR failed: %s", e)

    @property
    def backend(self) -> str:
        return "redis"


def _create_cache() -> _InMemoryCache | _RedisCache:
    """Create the best available cache backend."""
    if REDIS_URL:
        try:
            import redis
            client = redis.from_url(REDIS_URL, decode_responses=True)
            client.ping()
            logger.info("Cache backend: Redis (%s)", REDIS_URL)
            return _RedisCache(client)
        except ImportError:
            logger.warning("REDIS_URL set but 'redis' package not installed — falling back to in-memory cache")
        except Exception as e:
            logger.warning("Redis connection failed (%s) — falling back to in-memory cache", e)

    logger.info("Cache backend: in-memory")
    return _InMemoryCache()


# Singleton cache instance — created on first import
search_cache = _create_cache()
