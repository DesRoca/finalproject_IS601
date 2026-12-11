import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.auth import redis as redis_module


def test_get_redis_creates_connection():
    mock_redis = MagicMock()

    with patch.object(
        redis_module.aioredis,
        "from_url",
        return_value=mock_redis,
    ) as mock_from_url:

        if hasattr(redis_module.get_redis, "redis"):
            delattr(redis_module.get_redis, "redis")

        async def run_test():
            return await redis_module.get_redis()

        from concurrent.futures import ThreadPoolExecutor
        import asyncio

        with ThreadPoolExecutor(max_workers=1) as executor:
            result = executor.submit(asyncio.run, run_test()).result()

    assert result == mock_redis
    mock_from_url.assert_called_once_with(
        redis_module.settings.REDIS_URL or "redis://localhost"
    )

    delattr(redis_module.get_redis, "redis")


def test_add_to_blacklist():
    mock_redis = MagicMock()
    mock_redis.set = AsyncMock()

    async def run_test():
        with patch(
            "app.auth.redis.get_redis",
            new_callable=AsyncMock,
            return_value=mock_redis,
        ):
            await redis_module.add_to_blacklist(
                jti="test-token",
                exp=3600,
            )

    from concurrent.futures import ThreadPoolExecutor
    import asyncio

    with ThreadPoolExecutor(max_workers=1) as executor:
        executor.submit(asyncio.run, run_test()).result()

    mock_redis.set.assert_awaited_once_with(
        "blacklist:test-token",
        "1",
        ex=3600,
    )


def test_is_blacklisted():
    mock_redis = MagicMock()
    mock_redis.exists = AsyncMock(return_value=1)

    async def run_test():
        with patch(
            "app.auth.redis.get_redis",
            new_callable=AsyncMock,
            return_value=mock_redis,
        ):
            return await redis_module.is_blacklisted("test-token")

    from concurrent.futures import ThreadPoolExecutor
    import asyncio

    with ThreadPoolExecutor(max_workers=1) as executor:
        result = executor.submit(asyncio.run, run_test()).result()

    assert result == 1
    mock_redis.exists.assert_awaited_once_with("blacklist:test-token")