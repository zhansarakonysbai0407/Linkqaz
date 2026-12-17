from app.main import app
from app.rate_limit import InMemoryRateLimitStore, consume_redis, rate_limit_policy
from test_api import client


def test_memory_rate_limit_allows_limit_then_blocks_with_retry_window():
    now = [100.0]
    store = InMemoryRateLimitStore(clock=lambda: now[0])

    assert store.consume("client-a", 2, 60).allowed
    assert store.consume("client-a", 2, 60).allowed
    blocked = store.consume("client-a", 2, 60)

    assert not blocked.allowed
    assert blocked.count == 3
    assert blocked.retry_after == 60

    now[0] = 160.1
    assert store.consume("client-a", 2, 60).allowed


def test_memory_rate_limit_keeps_clients_in_separate_buckets():
    store = InMemoryRateLimitStore(clock=lambda: 10.0)

    assert store.consume("client-a", 1, 60).allowed
    assert not store.consume("client-a", 1, 60).allowed
    assert store.consume("client-b", 1, 60).allowed


def test_rate_limit_policy_covers_all_high_risk_route_groups():
    assert rate_limit_policy("POST", "/api/v1/auth/register") == ("register", 5, 60)
    assert rate_limit_policy("POST", "/api/v1/auth/login") == ("login", 10, 60)
    assert rate_limit_policy("POST", "/api/v1/creators/sample_user/leads") == ("public-leads", 10, 60)
    assert rate_limit_policy("GET", "/r/123") == ("tracked-redirects", 60, 60)
    assert rate_limit_policy("GET", "/api/v1/auth/me") is None


def test_registration_endpoint_returns_429_and_retry_after_after_limit(monkeypatch):
    monkeypatch.setattr(app.state, "rate_limit_store", InMemoryRateLimitStore(clock=lambda: 100.0), raising=False)
    monkeypatch.setattr(app.state, "enable_rate_limit_tests", True, raising=False)
    monkeypatch.setenv("APP_ENV", "test")

    responses = [
        client.post("/api/v1/auth/register", json={})
        for _ in range(6)
    ]

    assert [response.status_code for response in responses[:5]] == [422] * 5
    assert responses[5].status_code == 429
    assert responses[5].json() == {"detail": "Too many requests. Please try again later."}
    assert int(responses[5].headers["Retry-After"]) > 0


class FakeRedis:
    def __init__(self):
        self.count = 0
        self.expiry = None

    async def incr(self, key):
        self.count += 1
        return self.count

    async def expire(self, key, seconds):
        self.expiry = seconds

    async def ttl(self, key):
        return self.expiry or 60


def test_redis_rate_limit_uses_shared_counter_and_sets_expiry_once():
    import asyncio

    redis = FakeRedis()
    first = asyncio.run(consume_redis(redis, "shared-key", 1, 60))
    second = asyncio.run(consume_redis(redis, "shared-key", 1, 60))

    assert first.allowed
    assert not second.allowed
    assert redis.count == 2
    assert redis.expiry == 60



def test_rate_limit_policy_reads_per_route_environment_configuration(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_REGISTER_PER_MINUTE", "2")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_PER_MINUTE", "3")
    monkeypatch.setenv("RATE_LIMIT_PUBLIC_LEADS_PER_MINUTE", "4")
    monkeypatch.setenv("RATE_LIMIT_TRACKED_REDIRECTS_PER_MINUTE", "5")

    assert rate_limit_policy("POST", "/api/v1/auth/register") == ("register", 2, 60)
    assert rate_limit_policy("POST", "/api/v1/auth/login") == ("login", 3, 60)
    assert rate_limit_policy("POST", "/api/v1/creators/demo/leads") == ("public-leads", 4, 60)
    assert rate_limit_policy("GET", "/r/123") == ("tracked-redirects", 5, 60)


def test_rate_limit_policy_rejects_non_positive_or_invalid_configuration(monkeypatch):
    import pytest

    monkeypatch.setenv("RATE_LIMIT_REGISTER_PER_MINUTE", "0")
    with pytest.raises(RuntimeError, match="RATE_LIMIT_REGISTER_PER_MINUTE"):
        rate_limit_policy("POST", "/api/v1/auth/register")

    monkeypatch.setenv("RATE_LIMIT_REGISTER_PER_MINUTE", "many")
    with pytest.raises(RuntimeError, match="RATE_LIMIT_REGISTER_PER_MINUTE"):
        rate_limit_policy("POST", "/api/v1/auth/register")


def test_email_action_requests_share_a_bounded_rate_limit():
    assert rate_limit_policy("POST", "/api/v1/auth/password-reset/request") == ("account-email-actions", 5, 60)
    assert rate_limit_policy("POST", "/api/v1/auth/verify-email/request") == ("account-email-actions", 5, 60)
