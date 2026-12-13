import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
import json
from typing import Any, AsyncGenerator, Dict, Optional, Set
import uuid

from app.core.config import settings
from app.core.logging import logger

try:
    import redis.asyncio as aioredis
    HAS_REDIS = True
except ImportError:
    HAS_REDIS = False


class CustomJsonEncoder(json.JSONEncoder):
    """Encodes UUIDs and Datetimes seamlessly for Pub/Sub wire protocols."""
    def default(self, obj):
        if isinstance(obj, uuid.UUID):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


class SubscriberQueue(asyncio.Queue):
    """Queue that records its owning event loop for thread-safe cross-loop dispatch."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.loop = asyncio.get_running_loop()
        except RuntimeError:
            self.loop = None


class PubSubService:
    """Redis PubSub Event Bus with Resilient In-Memory Queuing.
    
    Provides low-latency publish/subscribe messaging across:
    - Route Corridor GPS Telemetry (`route:{route_id}:telemetry`)
    - High-Priority Emergency SOS Broadcasts (`sos:alerts`)
    - Dynamic Vehicle Headcount Changes (`trip:{trip_run_id}:occupancy`)
    
    Features dual-engine dispatch:
    - Publishes to Redis channel if Redis is active (for multi-worker clusters).
    - Broadcasts to in-process async subscriber queues (for instant sub-millisecond local WebSockets & test harnesses).
    """

    def __init__(self):
        self._redis_client: Optional[Any] = None
        self._redis_failed: bool = False
        self._subscribers: Dict[str, Set[asyncio.Queue]] = {}
        self._lock = asyncio.Lock()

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
                logger.info("PubSubService connected to Redis instance successfully.")
            except Exception as e:
                logger.warning(f"PubSub Redis connection failed ({e}). Running in in-memory event bus mode.")
                self._redis_failed = True
                self._redis_client = None
        return self._redis_client

    def subscribe(self, channel: str) -> asyncio.Queue:
        """Subscribes an async Queue to a named channel."""
        queue: asyncio.Queue = SubscriberQueue()
        if channel not in self._subscribers:
            self._subscribers[channel] = set()
        self._subscribers[channel].add(queue)
        logger.debug(f"Subscribed queue to channel '{channel}' (Total listeners: {len(self._subscribers[channel])})")
        return queue

    def unsubscribe(self, channel: str, queue: asyncio.Queue):
        """Unsubscribes a Queue from a named channel."""
        if channel in self._subscribers:
            self._subscribers[channel].discard(queue)
            if not self._subscribers[channel]:
                del self._subscribers[channel]
            logger.debug(f"Unsubscribed queue from channel '{channel}'")

    @asynccontextmanager
    async def listen(self, channel: str) -> AsyncGenerator[asyncio.Queue, None]:
        """Context manager for subscribing and unsubscribing cleanly."""
        queue = self.subscribe(channel)
        try:
            yield queue
        finally:
            self.unsubscribe(channel, queue)

    async def publish(self, channel: str, payload: Any):
        """Broadcasts a payload to local queue subscribers and Redis PubSub channel."""
        # Normalize payload to dictionary/string
        if not isinstance(payload, str):
            json_str = json.dumps(payload, cls=CustomJsonEncoder)
            message_dict = json.loads(json_str)
        else:
            json_str = payload
            try:
                message_dict = json.loads(payload)
            except Exception:
                message_dict = {"message": payload}

        # 1. Distribute to in-memory listeners (thread-safe cross-loop support)
        subscribers = self._subscribers.get(channel, set()).copy()
        current_loop = None
        try:
            current_loop = asyncio.get_running_loop()
        except RuntimeError:
            pass

        for queue in subscribers:
            try:
                target_loop = getattr(queue, "loop", None)
                if target_loop and target_loop.is_running() and target_loop != current_loop:
                    target_loop.call_soon_threadsafe(queue.put_nowait, message_dict)
                else:
                    queue.put_nowait(message_dict)
            except asyncio.QueueFull:
                logger.warning(f"Queue full for listener on channel {channel}, dropping message")
            except Exception as e:
                logger.debug(f"Subscriber delivery exception: {e}")

        # 2. Distribute to Redis if available
        redis = await self._get_redis()
        if redis:
            try:
                await redis.publish(channel, json_str)
            except Exception as e:
                logger.warning(f"Redis publish to channel '{channel}' failed: {e}")

        logger.debug(f"Published event to channel '{channel}' ({len(subscribers)} local listeners)")

    # Channel Key Helpers
    @staticmethod
    def route_telemetry_channel(route_id: uuid.UUID) -> str:
        return f"route:{route_id}:telemetry"

    @staticmethod
    def sos_channel() -> str:
        return "sos:alerts"

    @staticmethod
    def trip_occupancy_channel(trip_run_id: uuid.UUID) -> str:
        return f"trip:{trip_run_id}:occupancy"


pubsub_service = PubSubService()

