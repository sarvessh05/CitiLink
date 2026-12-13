import asyncio
import time
from typing import Dict, Optional, Tuple
from app.core.config import settings
from app.core.logging import logger

try:
    import redis.asyncio as aioredis
    HAS_REDIS = True
except ImportError:
    HAS_REDIS = False


class CacheService:
    """Cache service managing OTP tokens and ephemeral data with Redis and in-memory fallback."""

    def __init__(self):
        self._redis_client: Optional[any] = None
        self._memory_cache: Dict[str, Tuple[str, float]] = {}  # key -> (value, expiry_timestamp)
        self._redis_failed: bool = False

    async def _get_redis(self):
        if not HAS_REDIS or self._redis_failed:
            return None
        if self._redis_client is None:
            try:
                redis_url = settings.REDIS_URL or f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}"
                client = aioredis.from_url(
                    redis_url,
                    decode_responses=True,
                    socket_connect_timeout=1.0,
                    socket_timeout=1.0,
                )
                await client.ping()
                self._redis_client = client
                logger.info("Connected to Redis instance successfully.")
            except Exception as e:
                logger.warning(f"Redis connection failed ({e}). Falling back to in-memory TTL cache.")
                self._redis_failed = True
                self._redis_client = None
        return self._redis_client

    async def set_otp(self, phone: str, otp: str, ttl_seconds: int = 300) -> bool:
        """Stores a 6-digit OTP for a normalized phone number with TTL."""
        key = f"otp:{phone}"
        redis = await self._get_redis()
        if redis:
            try:
                await redis.set(key, otp, ex=ttl_seconds)
                return True
            except Exception as e:
                logger.warning(f"Redis set failed ({e}), writing to in-memory cache.")

        # In-memory TTL fallback
        expiry = time.time() + ttl_seconds
        self._memory_cache[key] = (otp, expiry)
        return True

    async def get_otp(self, phone: str) -> Optional[str]:
        """Retrieves active OTP for a given phone number if not expired."""
        key = f"otp:{phone}"
        redis = await self._get_redis()
        if redis:
            try:
                val = await redis.get(key)
                if val:
                    return str(val)
            except Exception as e:
                logger.warning(f"Redis get failed ({e}), reading from in-memory cache.")

        # Check in-memory fallback
        if key in self._memory_cache:
            val, expiry = self._memory_cache[key]
            if time.time() < expiry:
                return val
            else:
                del self._memory_cache[key]
        return None

    async def delete_otp(self, phone: str) -> bool:
        """Removes OTP from cache upon successful validation."""
        key = f"otp:{phone}"
        redis = await self._get_redis()
        if redis:
            try:
                await redis.delete(key)
            except Exception as e:
                logger.warning(f"Redis delete failed: {e}")

        if key in self._memory_cache:
            del self._memory_cache[key]
        return True

    async def set(self, key: str, value: any, ttl_seconds: int = 300) -> bool:
        """Stores arbitrary serializable data with TTL."""
        import json
        if isinstance(value, (dict, list, bool, int, float)):
            payload_str = json.dumps(value)
        else:
            payload_str = str(value)

        redis = await self._get_redis()
        if redis:
            try:
                await redis.set(key, payload_str, ex=ttl_seconds)
                return True
            except Exception as e:
                logger.warning(f"Redis set failed ({e}), writing to in-memory cache.")

        expiry = time.time() + ttl_seconds
        self._memory_cache[key] = (payload_str, expiry)
        return True

    async def get(self, key: str) -> Optional[any]:
        """Retrieves and deserializes data for a given key if not expired."""
        import json
        raw_val = None
        redis = await self._get_redis()
        if redis:
            try:
                val = await redis.get(key)
                if val:
                    raw_val = str(val)
            except Exception as e:
                logger.warning(f"Redis get failed ({e}), reading from in-memory cache.")

        if raw_val is None and key in self._memory_cache:
            val, expiry = self._memory_cache[key]
            if time.time() < expiry:
                raw_val = val
            else:
                del self._memory_cache[key]

        if raw_val is not None:
            try:
                return json.loads(raw_val)
            except Exception:
                return raw_val
        return None

    async def delete(self, key: str) -> bool:
        """Removes a key from cache."""
        redis = await self._get_redis()
        if redis:
            try:
                await redis.delete(key)
            except Exception as e:
                logger.warning(f"Redis delete failed: {e}")

        if key in self._memory_cache:
            del self._memory_cache[key]
        return True

    def clear_memory_cache(self):
        """Helper for test suites to reset memory cache state."""
        self._memory_cache.clear()


# Global singleton instance
cache_service = CacheService()

