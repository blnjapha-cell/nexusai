"""Redis async client wrapper."""
import os
import aioredis
from loguru import logger


class RedisClient:
    @staticmethod
    async def connect():
        url = os.getenv("REDIS_URL", "redis://:redis_secret@localhost:6379/0")
        try:
            client = await aioredis.from_url(url, decode_responses=True)
            await client.ping()
            logger.info("✅ Redis connection established")
            return client
        except Exception as e:
            logger.warning(f"⚠️  Redis not available: {e} — running without cache")
            return None
