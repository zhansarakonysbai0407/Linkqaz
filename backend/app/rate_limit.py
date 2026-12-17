from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    count: int
    retry_after: int


class InMemoryRateLimitStore:
    """Development/test fixed-window store. Production uses Redis."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._windows: dict[str, tuple[int, float]] = {}

    def consume(self, key: str, limit: int, window_seconds: int) -> RateLimitDecision:
        now = self._clock()
        count, expires_at = self._windows.get(key, (0, now + window_seconds))
        if now >= expires_at:
            count, expires_at = 0, now + window_seconds
        count += 1
        self._windows[key] = (count, expires_at)
        retry_after = max(1, int(expires_at - now + 0.999))
        return RateLimitDecision(count <= limit, count, retry_after)


def rate_limit_policy(method: str, path: str) -> tuple[str, int, int] | None:
    """Return a stable bucket name, request limit, and fixed window in seconds."""
    if method == "POST" and path == "/api/v1/auth/register":
        return ("register", 5, 60)
    if method == "POST" and path == "/api/v1/auth/login":
        return ("login", 10, 60)
    if method == "POST" and path.startswith("/api/v1/creators/") and path.endswith("/leads"):
        return ("public-leads", 10, 60)
    if method == "GET" and path.startswith("/r/") and path.removeprefix("/r/").isdigit():
        return ("tracked-redirects", 60, 60)
    return None


async def consume_redis(redis, key: str, limit: int, window_seconds: int) -> RateLimitDecision:
    """Increment a shared Redis counter and set expiry only for its first request."""
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, window_seconds)
    ttl = await redis.ttl(key)
    retry_after = max(1, int(ttl if ttl and ttl > 0 else window_seconds))
    return RateLimitDecision(count <= limit, count, retry_after)
