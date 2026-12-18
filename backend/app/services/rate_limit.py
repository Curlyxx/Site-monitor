import logging

from fastapi import HTTPException, Request, status
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings

logger = logging.getLogger(__name__)
_redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)

# Helper function to generate Redis keys for login attempts based on IP and username
def _keys(request: Request, username: str) -> tuple[str, str]:
    ip = request.client.host if request.client else "unknown"
    return (
        f"rl:login:ip:{ip}",
        f"rl:login:ipuser:{ip}:{username.lower()[:100]}",
    )

# Check if the login attempts have exceeded the limit
async def check_login_limit(request: Request, username: str) -> None:
    ip_key, user_key = _keys(request, username)
    try:
        ip_n, user_n = await _redis.mget(ip_key, user_key)
        if (
            int(ip_n or 0) >= settings.LOGIN_MAX_PER_IP
            or int(user_n or 0) >= settings.LOGIN_MAX_PER_USER
        ):
            ttl = max(await _redis.ttl(ip_key), await _redis.ttl(user_key), 1)
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "Too many login attempts, try again later",
                headers={"Retry-After": str(ttl)},
            )
    except RedisError:
        logger.warning("Login rate limit unavailable (Redis error)")

# Record a failed login attempt for the given IP and username
async def register_login_failure(request: Request, username: str) -> None:
    try:
        async with _redis.pipeline(transaction=True) as pipe:
            for key in _keys(request, username):
                pipe.incr(key)
                pipe.expire(key, settings.LOGIN_WINDOW_SECONDS, nx=True)
            await pipe.execute()
    except RedisError:
        logger.warning("Could not record login failure (Redis error)")


async def clear_login_failures(request: Request, username: str) -> None:
    try:
        await _redis.delete(_keys(request, username)[1])
    except RedisError:
        pass