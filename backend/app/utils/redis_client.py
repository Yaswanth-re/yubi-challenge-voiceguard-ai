import logging
from typing import Optional

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)

_redis_client: Optional[aioredis.Redis] = None


async def get_redis() -> Optional[aioredis.Redis]:
    global _redis_client
    if _redis_client is None:
        try:
            _redis_client = aioredis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_timeout=2.0,
            )
            await _redis_client.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.warning(f"Redis unavailable: {e}. Rate limiting disabled.")
            _redis_client = None
    return _redis_client


async def check_rate_limit(key: str, limit: int, window: int = 60) -> bool:
    redis = await get_redis()
    if redis is None:
        return True
    try:
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window)
        return count <= limit
    except Exception:
        return True


async def cache_set(key: str, value: str, ttl: int = 300) -> bool:
    redis = await get_redis()
    if redis is None:
        return False
    try:
        await redis.setex(key, ttl, value)
        return True
    except Exception:
        return False


async def cache_get(key: str) -> Optional[str]:
    redis = await get_redis()
    if redis is None:
        return None
    try:
        return await redis.get(key)
    except Exception:
        return None
