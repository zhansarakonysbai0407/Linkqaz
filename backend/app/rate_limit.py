from __future__ import annotations

import os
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


def _positive_limit(name: str, default: int) -> int:
    """Read a positive per-minute limit from the environment."""
    raw = os.getenv(name, str(default)).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a positive integer") from exc
    if value < 1:
        raise RuntimeError(f"{name} must be a positive integer")
    return value


def rate_limit_policy(method: str, path: str) -> tuple[str, int, int] | None:
    """Return a stable bucket name, configurable request limit, and window."""
    if method == "POST" and path == "/api/v1/auth/register":
        return ("register", _positive_limit("RATE_LIMIT_REGISTER_PER_MINUTE", 5), 60)
    if method == "POST" and path == "/api/v1/auth/login":
        return ("login", _positive_limit("RATE_LIMIT_LOGIN_PER_MINUTE", 10), 60)
    if method == "POST" and path in {"/api/v1/auth/password-reset/request", "/api/v1/auth/verify-email/request"}:
        return ("account-email-actions", _positive_limit("RATE_LIMIT_ACCOUNT_EMAIL_ACTIONS_PER_MINUTE", 5), 60)
    if method == "POST" and path.startswith("/api/v1/creators/") and path.endswith("/leads"):
        return ("public-leads", _positive_limit("RATE_LIMIT_PUBLIC_LEADS_PER_MINUTE", 10), 60)
    if method == "GET" and path.startswith("/r/") and path.removeprefix("/r/").isdigit():
        return ("tracked-redirects", _positive_limit("RATE_LIMIT_TRACKED_REDIRECTS_PER_MINUTE", 60), 60)
    return None


async def consume_redis(redis, key: str, limit: int, window_seconds: int) -> RateLimitDecision:
    """Increment a shared Redis counter and set expiry only for its first request."""
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, window_seconds)
    ttl = await redis.ttl(key)
    retry_after = max(1, int(ttl if ttl and ttl > 0 else window_seconds))
    return RateLimitDecision(count <= limit, count, retry_after)
