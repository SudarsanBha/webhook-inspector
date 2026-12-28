from redis.asyncio import Redis

RATE_LIMIT = 60
RATE_WINDOW_SECONDS = 60

RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

local ttl = redis.call("TTL", KEYS[1])

return {current, ttl}
"""


async def check_rate_limit(
    redis: Redis,
    endpoint_id: int,
) -> tuple[bool, int]:
    key = f"webhook:rate_limit:{endpoint_id}"

    result = await redis.eval(
        RATE_LIMIT_SCRIPT,
        1,
        key,
        RATE_WINDOW_SECONDS,
    )

    request_count = int(result[0])
    remaining_ttl = int(result[1])

    allowed = request_count <= RATE_LIMIT

    return allowed, remaining_ttl
