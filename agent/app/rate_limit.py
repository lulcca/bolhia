import time

from redis.asyncio import Redis


class RateLimiter:
    """Counts each visitor's messages per minute in Redis ("fixed window").

    Every minute gets its own counter, e.g. `rate:<agent>:<ip>:29475123`. Redis deletes it after
    60 seconds, so nothing needs cleaning up. Trade-off: the counter resets on the minute, so a
    visitor could send `limit` messages at 12:00:59 and `limit` more at 12:01:00. Fine for a chat.
    """

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def allow(self, key: str, limit: int) -> bool:
        minute = int(time.time() // 60)
        counter = f"rate:{key}:{minute}"
        # A pipeline sends both commands in one round trip, and they run together (no other command in between).
        async with self.redis.pipeline(transaction=True) as pipe:
            count, _ = await pipe.incr(counter).expire(counter, 60).execute()
        return count <= limit
