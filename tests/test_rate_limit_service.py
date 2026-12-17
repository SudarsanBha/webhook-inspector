import pytest
import asyncio
from app.services.rate_limit_service import check_rate_limit

@pytest.mark.anyio
async def test_check_rate_limit_allows_first_request(redis_client):
    allowed, ttl = await check_rate_limit(
        redis=redis_client,
        endpoint_id=1,
    )
    assert allowed is True
    assert 0 < ttl <= 60


@pytest.mark.anyio
async def test_check_rate_limit_blocks_request_after_limit(redis_client):
    for _ in range(60):
        allowed, ttl = await check_rate_limit(
            redis=redis_client,
            endpoint_id=2,
        )
        assert allowed is True

    allowed, ttl = await check_rate_limit(
        redis=redis_client,
        endpoint_id=2,
    )
    assert allowed is False
    assert 0 < ttl <= 60


@pytest.mark.anyio
async def test_check_rate_limit_isolated_between_end_points(redis_client):
    allowed_a, ttl = await check_rate_limit(
        redis=redis_client,
        endpoint_id=23,
    )

    allowed_b, ttl = await check_rate_limit(
        redis=redis_client,
        endpoint_id=22,
    )
    
    assert allowed_a is True
    assert allowed_b is True


@pytest.mark.anyio
async def test_rate_limit_counter_expires(redis_client):
    key = "webhook:rate_limit:32"

    await redis_client.set(key, 60, ex=1)

    await asyncio.sleep(1.1)

    allowed, ttl = await check_rate_limit(
        redis=redis_client,
        endpoint_id=32,
    )
    assert allowed is True
    assert 0 < ttl <= 60